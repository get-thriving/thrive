"""Tests for the SQLite storage engine and its units of work."""

import abc
import types
from typing import Generic, TypeVar

import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.entity import ParentLink, RootEntity, entity
from jupiter.framework.record import Record, record
from jupiter.framework.storage.repository import (
    LeafEntityRepository,
    RecordRepository,
    Repository,
)
from jupiter.framework.storage.sqlite.repository import (
    SqliteCrownEntityRepository,
    SqliteLeafEntityRepository,
    SqliteRecordRepository,
    SqliteRepository,
    SqliteRootEntityRepository,
    SqliteTrunkEntityRepository,
)
from jupiter.framework.storage.sqlite.storage_engine import (
    SqliteDomainStorageEngine,
    SqliteDomainUnitOfWork,
)
from jupiter.framework.testing import sample
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.book_name import BookName
from jupiter.framework.testing.sample.library import Library
from jupiter.framework.testing.sample.review import Review
from jupiter.framework.testing.sample.shelf import Shelf
from jupiter.framework.testing.sample_builders import a_book
from jupiter.framework.testing.sample_world import SqliteSampleWorld
from sqlalchemy import func, select

_T = TypeVar("_T", bound=Book)


class BookRepository(LeafEntityRepository[Book], abc.ABC):
    """What the domain asks of the books."""

    @abc.abstractmethod
    async def find_by_name(self, name: BookName) -> Book | None:
        """A book by its name."""


class SqliteBookRepository(SqliteLeafEntityRepository[Book], BookRepository):
    """Books, with a query of their own."""

    async def find_by_name(self, name: BookName) -> Book | None:
        """A book by its name."""
        row = (
            await self._connection.execute(
                select(self._table).where(self._table.c.name == name.the_name)
            )
        ).first()
        return None if row is None else self._row_to_entity(row)


class ReviewRepository(RecordRepository[Review, str], abc.ABC):
    """What the domain asks of the reviews."""


class SqliteReviewRepository(SqliteRecordRepository[Review, str], ReviewRepository):
    """Reviews, found but never stored by these tests."""

    async def create(self, record: Review) -> Review:
        """Not needed."""
        raise NotImplementedError

    async def save(self, record: Review) -> Review:
        """Not needed."""
        raise NotImplementedError

    async def remove(self, key: str) -> None:
        """Not needed."""
        raise NotImplementedError

    async def load_by_key_optional(self, key: str) -> Review | None:
        """Not needed."""
        raise NotImplementedError

    async def find_all(self, parent_ref_id: EntityId | list[EntityId]) -> list[Review]:
        """Not needed."""
        raise NotImplementedError


class ShelfCountRepository(Repository, abc.ABC):
    """A repository of no entity."""

    @abc.abstractmethod
    async def count(self) -> int:
        """How many shelves there are."""


class SqliteShelfCountRepository(SqliteRepository, ShelfCountRepository):
    """Counts the shelves."""

    async def count(self) -> int:
        """How many shelves there are."""
        shelf = self._metadata.tables["shelf"]
        return (
            await self._connection.execute(select(func.count()).select_from(shelf))
        ).scalar_one()


class SqliteAnyBookRepository(SqliteLeafEntityRepository[_T], Generic[_T]):
    """Still generic, so not the repository of any one entity."""


@entity
class _Stranger(RootEntity):
    """An entity of no module the engine was built from."""


@record("Book")
class _StrayNote(Record):
    """A record of no module the engine was built from."""

    book: ParentLink


def _module(name: str, *classes: type) -> types.ModuleType:
    """A module that defines these classes, as the engine's search sees it."""
    module = types.ModuleType(name)
    for cls in classes:
        module.__dict__[cls.__name__] = cls
    for cls in classes:
        cls.__module__ = name
    return module


def _repositories_module() -> types.ModuleType:
    module = _module(
        "sample_repositories",
        SqliteBookRepository,
        SqliteReviewRepository,
        SqliteShelfCountRepository,
        SqliteAnyBookRepository,
    )
    # Imported, not defined here: skipped.
    module.__dict__["SqliteRootEntityRepository"] = SqliteRootEntityRepository
    return module


async def _engine_with(
    sqlite_sample_world: SqliteSampleWorld, *modules: types.ModuleType
) -> SqliteDomainStorageEngine:
    engine = SqliteDomainStorageEngine.build_from_module_root(
        sqlite_sample_world.codecs, sqlite_sample_world.connection, sample, *modules
    )
    await engine.initialize()
    return engine


async def test_every_entity_gets_a_standard_repository(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """Of the kind its entity is, and records get the ones they bring."""
    async with sqlite_sample_world.uow() as uow:
        assert uow.get_for_record(Review) is not None
        assert isinstance(uow.get_for(Library), SqliteRootEntityRepository)
        assert isinstance(uow.get_for(Shelf), SqliteTrunkEntityRepository)
        assert isinstance(uow.get_for(Book), SqliteCrownEntityRepository)


async def test_an_unknown_type_has_no_repository(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """Asking for one is an error."""
    async with sqlite_sample_world.uow() as uow:
        with pytest.raises(ValueError, match="No repository for entity type"):
            uow.get_for(_Stranger)
        with pytest.raises(ValueError, match="No repository for type"):
            uow.get(ShelfCountRepository)
        with pytest.raises(ValueError, match="No repository for record type"):
            uow.get_for_record(_StrayNote)


async def test_custom_repositories_are_found(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """By their entity, by their record, and by their abstract repository."""
    engine = await _engine_with(sqlite_sample_world, _repositories_module())
    shelf = await sqlite_sample_world.new_shelf()
    await sqlite_sample_world.new_book(shelf, "Dune")

    async with engine.get_unit_of_work() as uow:
        books = uow.get_for(Book)
        assert isinstance(books, SqliteBookRepository)
        assert isinstance(uow.get(BookRepository), SqliteBookRepository)
        found = await uow.get(BookRepository).find_by_name(BookName("Dune"))
        missing = await uow.get(BookRepository).find_by_name(BookName("Emma"))
        assert isinstance(uow.get_for_record(Review), SqliteReviewRepository)
        assert isinstance(uow.get(ReviewRepository), SqliteReviewRepository)
        shelves = await uow.get(ShelfCountRepository).count()
        assert isinstance(uow.get_for(Library), SqliteRootEntityRepository)

    assert found is not None
    assert found.name == BookName("Dune")
    assert missing is None
    assert shelves == 1


def test_an_entity_cannot_have_two_repositories(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """Two modules that both store the books are a mistake."""
    first = _module("first_books", SqliteBookRepository)
    second = _module(
        "second_books", type("SqliteBookRepository", (SqliteBookRepository,), {})
    )

    with pytest.raises(Exception, match="already has a repository"):
        SqliteDomainStorageEngine.build_from_module_root(
            sqlite_sample_world.codecs, sqlite_sample_world.connection, first, second
        )


def test_a_record_cannot_have_two_repositories(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """Nor two that both store the reviews."""
    first = _module("first_reviews", SqliteReviewRepository)
    second = _module(
        "second_reviews", type("SqliteReviewRepository", (SqliteReviewRepository,), {})
    )

    with pytest.raises(Exception, match="already has a repository"):
        SqliteDomainStorageEngine.build_from_module_root(
            sqlite_sample_world.codecs, sqlite_sample_world.connection, first, second
        )


async def test_a_unit_of_work_rolls_back_on_an_error(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """Nothing done in it is kept."""
    shelf = await sqlite_sample_world.new_shelf()

    async def change_my_mind() -> None:
        async with sqlite_sample_world.uow() as uow:
            await uow.get_for(Book).create(
                a_book(None, shelf_ref_id=shelf.ref_id.the_id)
            )
            raise RuntimeError("changed my mind")

    with pytest.raises(RuntimeError, match="changed my mind"):
        await change_my_mind()

    async with sqlite_sample_world.uow() as uow:
        assert await uow.get_for(Book).find_all(shelf.ref_id) == []


async def test_a_unit_of_work_is_its_own_context(
    sqlite_sample_world: SqliteSampleWorld,
) -> None:
    """Entering it gives it back, and leaving it does nothing more."""
    async with sqlite_sample_world.uow() as uow:
        assert isinstance(uow, SqliteDomainUnitOfWork)
        with uow as entered:
            assert entered is uow
