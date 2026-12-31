"""Finding the repositories that a storage engine builds for a domain.

A storage engine is given the root modules of a domain, and finds in them:

* the repositories of entities and records, each tied to the entity or record
  it stores and to the abstract repository the domain asks for,
* the other repositories, tied to the abstract repository they implement,
* the removal hooks,
* and the entities with no repository of their own, which get a standard one.

The engines differ only in the base classes their repositories derive from,
which they hand in.
"""

import dataclasses
import inspect
from collections.abc import Callable, Iterator, Sequence
from types import ModuleType
from typing import Generic, TypeVar, cast, get_args, get_origin

from jupiter.framework.entity import Entity
from jupiter.framework.realm.realm import RealmCodecRegistry
from jupiter.framework.record import Record
from jupiter.framework.storage.removal_hook import RemovalHook
from jupiter.framework.storage.repository import (
    EntityRepository,
    RecordRepository,
    Repository,
)
from jupiter.framework.utils.utils import find_all_modules
from sqlalchemy import MetaData

_EntityRepositoryT = TypeVar("_EntityRepositoryT")
_RecordRepositoryT = TypeVar("_RecordRepositoryT")
_RepositoryT = TypeVar("_RepositoryT")
_ConceptT = TypeVar("_ConceptT", Entity, Record)
_ConcreteT = TypeVar("_ConcreteT")
_BaseT = TypeVar("_BaseT")


@dataclasses.dataclass(frozen=True)
class FoundRepositories(Generic[_EntityRepositoryT, _RecordRepositoryT, _RepositoryT]):
    """What an engine builds its units of work from."""

    entity_repository_factories: dict[type[Entity], type[_EntityRepositoryT]]
    record_repository_factories: dict[type[Record], type[_RecordRepositoryT]]
    repository_factories: dict[type[Repository], type[_RepositoryT]]
    removal_hooks: list[RemovalHook]


def find_repositories(
    module_roots: Sequence[ModuleType],
    *,
    entity_repository_base: type[_EntityRepositoryT],
    record_repository_base: type[_RecordRepositoryT],
    repository_base: type[_RepositoryT],
    standard_entity_repositories: Sequence[tuple[type[Entity], type]],
) -> FoundRepositories[_EntityRepositoryT, _RecordRepositoryT, _RepositoryT]:
    """Find the repositories of a domain, for an engine.

    `standard_entity_repositories` pairs each kind of entity (root, stub, ...)
    with the repository that an entity of that kind gets when its domain gives
    it none. They are tried in order.
    """
    entity_repository_factories: dict[type[Entity], type[_EntityRepositoryT]] = {}
    record_repository_factories: dict[type[Record], type[_RecordRepositoryT]] = {}
    repository_factories: dict[type[Repository], type] = {}
    removal_hooks: list[RemovalHook] = []

    all_modules = find_all_modules(*module_roots)

    for module in all_modules:
        for entity_type, abstract_type, concrete_type in _concept_repositories(
            module, Entity, EntityRepository, entity_repository_base
        ):
            if entity_type in entity_repository_factories:
                raise Exception(f"Entity type {entity_type} already has a repository")
            entity_repository_factories[entity_type] = concrete_type
            if abstract_type in repository_factories:
                raise Exception(
                    f"Abstract repository type {abstract_type} already has a repository"
                )
            repository_factories[abstract_type] = concrete_type

        for record_type, abstract_type, concrete_record_type in _concept_repositories(
            module, Record, RecordRepository, record_repository_base
        ):
            if record_type in record_repository_factories:
                raise Exception(f"Record type {record_type} already has a repository")
            record_repository_factories[record_type] = concrete_record_type
            if abstract_type in repository_factories:
                raise Exception(
                    f"Abstract repository type {abstract_type} already has a repository"
                )
            repository_factories[abstract_type] = concrete_record_type

        removal_hooks.extend(_removal_hooks(module))

        for abstract_type, concrete_other_type in _other_repositories(
            module, repository_base
        ):
            repository_factories.setdefault(abstract_type, concrete_other_type)

    for module in all_modules:
        for entity_type in _defined_in(module, Entity):
            if entity_type not in entity_repository_factories:
                entity_repository_factories[entity_type] = cast(
                    type[_EntityRepositoryT],
                    _standard_repository(entity_type, standard_entity_repositories),
                )

    return FoundRepositories(
        entity_repository_factories=entity_repository_factories,
        record_repository_factories=record_repository_factories,
        repository_factories=cast(
            dict[type[Repository], type[_RepositoryT]], repository_factories
        ),
        removal_hooks=removal_hooks,
    )


def _defined_in(module: ModuleType, base: type[_BaseT]) -> Iterator[type[_BaseT]]:
    """The subclasses of a base that a module defines, not those it imports."""
    for obj in module.__dict__.values():
        if (
            isinstance(obj, type)
            and issubclass(obj, base)
            and obj.__module__ == module.__name__
        ):
            yield obj


def _concrete_repositories(
    module: ModuleType, abstract_base: type[Repository], concrete_base: type[_ConcreteT]
) -> Iterator[type[_ConcreteT]]:
    """The repositories a module defines that derive from both bases.

    Leaving out those still generic: they are bases for repositories, not ones.
    """
    for obj in _defined_in(module, abstract_base):
        if issubclass(obj, concrete_base) and not getattr(obj, "__parameters__", ()):
            yield obj


def _concept_repositories(
    module: ModuleType,
    concept: type[_ConceptT],
    abstract_base: type[Repository],
    concrete_base: type[_ConcreteT],
) -> Iterator[tuple[type[_ConceptT], type[Repository], type[_ConcreteT]]]:
    """The concrete repositories a module defines for entities, or records.

    Each comes with the entity or record it stores, and the abstract repository
    it implements, which is the first of its bases that is one.
    """
    for obj in _concrete_repositories(module, abstract_base, concrete_base):

        concept_type = _the_concept(obj, concept)
        if concept_type is None:
            raise Exception(
                f"Could not figure out {concept.__name__.lower()} type for repository: {obj}"
            )

        abstract_type = next(
            (
                base
                for base in getattr(obj, "__orig_bases__", ())
                if isinstance(base, type) and issubclass(base, abstract_base)
            ),
            None,
        )
        if abstract_type is None:
            raise Exception(
                f"Could not figure out abstract repository type for repository: {obj}"
            )

        yield concept_type, abstract_type, obj


def _the_concept(the_type: type, concept: type[_ConceptT]) -> type[_ConceptT] | None:
    """The entity or record a repository is for, from the arguments of its bases."""
    for base in getattr(the_type, "__orig_bases__", ()):
        for base_arg in get_args(base):
            if isinstance(base_arg, type) and issubclass(base_arg, concept):
                return base_arg
        origin = get_origin(base)
        if origin is not None:
            found = _the_concept(origin, concept)
            if found is not None:
                return found
    return None


def _other_repositories(
    module: ModuleType, concrete_base: type[_ConcreteT]
) -> Iterator[tuple[type[Repository], type[_ConcreteT]]]:
    """The repositories of neither entities nor records that a module defines.

    Each comes with the abstract repository it implements: the first of the
    classes it derives from that is a repository.
    """
    for obj in _concrete_repositories(module, Repository, concrete_base):
        abstract_type = next(
            base for base in obj.mro()[1:] if issubclass(base, Repository)
        )
        yield abstract_type, obj


def _removal_hooks(module: ModuleType) -> Iterator[RemovalHook]:
    """One of each removal hook a module defines."""
    for obj in _defined_in(module, RemovalHook):
        if not inspect.isabstract(obj):
            yield obj()


def _standard_repository(
    entity_type: type[Entity],
    standard_entity_repositories: Sequence[tuple[type[Entity], type]],
) -> type:
    """The standard repository for an entity its domain gives none."""
    for kind, standard in standard_entity_repositories:
        if issubclass(entity_type, kind):
            return type(
                f"{standard.__name__}_{entity_type.__name__}",
                (standard,),
                {"__init__": _standard_init(standard, entity_type)},
            )
    raise Exception(f"Unknown entity type: {entity_type}")


def _standard_init(
    standard: type, entity_type: type[Entity]
) -> Callable[[object, RealmCodecRegistry, object, MetaData], None]:
    """The constructor of a standard repository: the engine's, for one entity."""

    def __init__(  # noqa: N807
        self: object,
        realm_codec_registry: RealmCodecRegistry,
        connection: object,
        metadata: MetaData,
    ) -> None:
        super(standard, self).__init__(  # type: ignore[arg-type,call-arg]
            realm_codec_registry, connection, metadata, entity_type=entity_type
        )

    return __init__
