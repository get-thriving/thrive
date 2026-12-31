"""Tests for how a storage engine finds the repositories of a domain.

The engine's own base classes are stood in for by the `_Store` ones here: the
search only looks at what derives from what.
"""

import abc
import types
from typing import Any, Generic, TypeVar

import pytest
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    CrownEntity,
    Entity,
    RootEntity,
    StubEntity,
    TrunkEntity,
)
from jupiter.framework.record import Record
from jupiter.framework.storage.discovery import find_repositories
from jupiter.framework.storage.removal_hook import RemovalHook
from jupiter.framework.storage.repository import (
    DomainUnitOfWork,
    LeafEntityRepository,
    RecordRepository,
    Repository,
)
from jupiter.framework.testing import sample
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.bookmark import Bookmark
from jupiter.framework.testing.sample.library import Library
from jupiter.framework.testing.sample.library_card import LibraryCard
from jupiter.framework.testing.sample.review import Review
from jupiter.framework.testing.sample.review_repository import ReviewRepository
from jupiter.framework.testing.sample.shelf import Shelf

_T = TypeVar("_T")


class _Store:
    """What the engine's repositories derive from."""

    def __init__(
        self,
        realm_codec_registry: object,
        connection: object,
        metadata: object,
        *,
        entity_type: type[Entity] | None = None,
    ) -> None:
        self.built_with = (realm_codec_registry, connection, metadata, entity_type)


class _EntityStore(_Store, Generic[_T]):
    """The engine's repositories of entities."""


class _RecordStore(_Store, Generic[_T]):
    """The engine's repositories of records."""


class _StandardRootStore(_EntityStore[_T], Generic[_T]):
    """What a root entity gets."""


class _StandardStubStore(_EntityStore[_T], Generic[_T]):
    """What a stub entity gets."""


class _StandardTrunkStore(_EntityStore[_T], Generic[_T]):
    """What a trunk entity gets."""


class _StandardCrownStore(_EntityStore[_T], Generic[_T]):
    """What a crown entity gets."""


_STANDARD = (
    (RootEntity, _StandardRootStore),
    (StubEntity, _StandardStubStore),
    (TrunkEntity, _StandardTrunkStore),
    (CrownEntity, _StandardCrownStore),
)


class BookRepository(LeafEntityRepository[Book], abc.ABC):
    """What the domain asks of the books."""


class _BookStore(_EntityStore[Book], BookRepository):  # type: ignore[misc]
    """The books."""


class _AnyBookStore(_EntityStore[_T], BookRepository, Generic[_T]):  # type: ignore[misc]
    """Still generic: a base for repositories, not one."""


class _ReviewStore(_RecordStore[Review], ReviewRepository):  # type: ignore[misc]
    """The reviews."""


class ShelfCountRepository(Repository, abc.ABC):
    """A repository of no entity or record."""


class _ShelfCountStore(_Store, ShelfCountRepository):
    """Counts the shelves."""


class _HeardRemovals(RemovalHook):
    """A hook the search builds."""

    async def entity_removed(
        self, ctx: DomainContext, uow: DomainUnitOfWork, entity: Entity
    ) -> None:
        """Nothing to do."""


class _AbstractHook(RemovalHook, abc.ABC):
    """Still abstract, so never built."""


def _module(*classes: type) -> types.ModuleType:
    """A module that defines these classes, as the search sees it."""
    module = types.ModuleType(__name__)
    for index, cls in enumerate(classes):
        module.__dict__[f"{cls.__name__}_{index}"] = cls
    return module


def _another(cls: type) -> type:
    """Another repository like this one, defined in this module too."""
    return type(cls.__name__, (cls,), {"__module__": __name__})


def _imported(cls: type) -> type:
    """A class as a module that imports it sees it: defined elsewhere."""
    return type(cls.__name__, (cls,), {"__module__": "elsewhere"})


def _find(*modules: types.ModuleType) -> Any:  # type: ignore[explicit-any]
    return find_repositories(
        modules,
        entity_repository_base=_EntityStore,
        record_repository_base=_RecordStore,
        repository_base=_Store,
        standard_entity_repositories=_STANDARD,
    )


def test_finds_the_repositories_of_entities_and_records_and_the_others() -> None:
    """By what they store, and by the abstract repository each implements."""
    found = _find(_module(_BookStore, _ReviewStore, _ShelfCountStore))

    assert found.entity_repository_factories == {Book: _BookStore}
    assert found.record_repository_factories == {Review: _ReviewStore}
    assert found.repository_factories == {
        BookRepository: _BookStore,
        ReviewRepository: _ReviewStore,
        ShelfCountRepository: _ShelfCountStore,
    }


def test_skips_what_a_module_imports_and_what_is_still_generic() -> None:
    """Only the concrete repositories a module defines are its own."""
    module = _module(_AnyBookStore, _imported(_ReviewStore))

    found = _find(module)

    assert found.entity_repository_factories == {}
    assert found.record_repository_factories == {}
    assert found.repository_factories == {}


def test_gives_each_entity_without_a_repository_the_standard_one_of_its_kind() -> None:
    """Built for that entity alone, with the engine's arguments."""
    found = _find(_module(_BookStore), sample)

    factories = found.entity_repository_factories
    assert factories[Book] is _BookStore
    assert issubclass(factories[Library], _StandardRootStore)
    assert issubclass(factories[LibraryCard], _StandardStubStore)
    assert issubclass(factories[Shelf], _StandardTrunkStore)
    assert issubclass(factories[Bookmark], _StandardCrownStore)
    assert factories[Library].__name__ == "_StandardRootStore_Library"
    assert factories[Shelf]("codecs", "connection", "metadata").built_with == (
        "codecs",
        "connection",
        "metadata",
        Shelf,
    )


def test_an_entity_of_no_known_kind_is_an_error() -> None:
    """An entity the engine has no standard repository for."""
    with pytest.raises(Exception, match="Unknown entity type"):
        find_repositories(
            [sample],
            entity_repository_base=_EntityStore,
            record_repository_base=_RecordStore,
            repository_base=_Store,
            standard_entity_repositories=_STANDARD[:1],
        )


def test_builds_one_of_each_concrete_removal_hook() -> None:
    """Not the abstract ones, nor those a module imports."""
    module = _module(_HeardRemovals, _AbstractHook, _imported(_HeardRemovals))

    (hook,) = _find(module).removal_hooks

    assert isinstance(hook, _HeardRemovals)


def test_an_entity_or_record_cannot_have_two_repositories() -> None:
    """Two modules that both store the books, or the reviews, are a mistake."""
    other_books = _another(_BookStore)
    other_reviews = _another(_ReviewStore)

    with pytest.raises(Exception, match="Entity type .* already has a repository"):
        _find(_module(_BookStore), _module(other_books))
    with pytest.raises(Exception, match="Record type .* already has a repository"):
        _find(_module(_ReviewStore), _module(other_reviews))


class _Note(Record):
    """A record other than the reviews."""


def test_an_abstract_repository_cannot_have_two_implementations() -> None:
    """Two repositories, of different entities or records, for one abstract one."""

    class _BookmarkStore(_EntityStore[Bookmark], BookRepository):  # type: ignore[misc]
        """Says it is the books' repository."""

    class _NoteStore(_RecordStore[_Note], ReviewRepository):  # type: ignore[misc]
        """Says it is the reviews' repository."""

    with pytest.raises(Exception, match="Abstract repository type .* already has"):
        _find(_module(_BookStore, _BookmarkStore))
    with pytest.raises(Exception, match="Abstract repository type .* already has"):
        _find(_module(_ReviewStore, _NoteStore))


def test_a_repository_must_say_what_it_stores() -> None:
    """One whose bases name no entity, or no record, is a mistake."""

    class _WhoKnowsRepository(LeafEntityRepository[Any], abc.ABC):  # type: ignore[explicit-any]
        """Of no entity in particular."""

    class _WhoKnowsStore(_EntityStore[Any], _WhoKnowsRepository):  # type: ignore[explicit-any,misc]
        """Stores no entity in particular."""

    class _WhatEverRepository(RecordRepository[Any, str], abc.ABC):  # type: ignore[explicit-any]
        """Of no record in particular."""

    class _WhatEverStore(_RecordStore[Any], _WhatEverRepository):  # type: ignore[explicit-any,misc]
        """Stores no record in particular."""

    with pytest.raises(Exception, match="Could not figure out entity type"):
        _find(_module(_WhoKnowsStore))
    with pytest.raises(Exception, match="Could not figure out record type"):
        _find(_module(_WhatEverStore))


def test_a_repository_must_name_the_abstract_one_it_implements() -> None:
    """As a plain base: as a generic alias it does not count."""

    class _BareBookStore(_EntityStore[Book], LeafEntityRepository[Book]):  # type: ignore[misc]
        """Implements only the generic repository of books."""

    class _BareReviewStore(_RecordStore[Review], RecordRepository[Review, str]):  # type: ignore[misc]
        """Implements only the generic repository of reviews."""

    with pytest.raises(Exception, match="abstract repository type"):
        _find(_module(_BareBookStore))
    with pytest.raises(Exception, match="abstract repository type"):
        _find(_module(_BareReviewStore))


class _OtherShelfCountStore(_Store, ShelfCountRepository):
    """Counts the shelves another way."""


def test_the_first_repository_of_an_abstract_one_wins() -> None:
    """A later module's repository does not replace an earlier one."""
    found = _find(_module(_ShelfCountStore), _module(_OtherShelfCountStore))

    assert found.repository_factories == {ShelfCountRepository: _ShelfCountStore}


class _KeyedBookStore(_EntityStore[Book], BookRepository, Generic[_T]):  # type: ignore[misc]
    """Books kept by a key of some type: the entity is in its own bases."""


class _BooksByIsbnStore(_KeyedBookStore[str], BookRepository):  # type: ignore[misc]
    """Books kept by their ISBN."""


def test_finds_what_a_repository_stores_through_its_generic_bases() -> None:
    """When its own arguments name no entity, those of the bases it comes from do."""
    found = _find(_module(_BooksByIsbnStore))

    assert found.entity_repository_factories == {Book: _BooksByIsbnStore}
