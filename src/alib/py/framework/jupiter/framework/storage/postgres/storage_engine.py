"""PostgreSQL storage engine generation code."""

import inspect
from collections.abc import AsyncIterator, Callable, Iterator, Sequence
from contextlib import asynccontextmanager
from types import GenericAlias, ModuleType, TracebackType
from typing import (
    Final,
    Generic,
    TypeVar,
    cast,
    get_args,
    get_origin,
    overload,
)

from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    CrownEntity,
    Entity,
    RootEntity,
    StubEntity,
    TrunkEntity,
)
from jupiter.framework.realm.realm import RealmCodecRegistry
from jupiter.framework.record import Record
from jupiter.framework.storage.postgres.connection import PostgresConnection
from jupiter.framework.storage.postgres.repository import (
    PostgresCrownEntityRepository,
    PostgresEntityRepository,
    PostgresRecordRepository,
    PostgresRepository,
    PostgresRootEntityRepository,
    PostgresStubEntityRepository,
    PostgresTrunkEntityRepository,
)
from jupiter.framework.storage.removal_hook import RemovalHook
from jupiter.framework.storage.repository import (
    CrownEntityRepository,
    DomainStorageEngine,
    DomainUnitOfWork,
    EntityRepository,
    RecordRepository,
    Repository,
    RootEntityRepository,
    StubEntityRepository,
    TrunkEntityRepository,
)
from jupiter.framework.utils.utils import find_all_modules
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

_RepositoryT = TypeVar("_RepositoryT", bound=Repository)
_RootEntityT = TypeVar("_RootEntityT", bound=RootEntity)
_StubEntityT = TypeVar("_StubEntityT", bound=StubEntity)
_TrunkEntityT = TypeVar("_TrunkEntityT", bound=TrunkEntity)
_CrownEntityT = TypeVar("_CrownEntityT", bound=CrownEntity)
_RecordT = TypeVar("_RecordT", bound=Record)


class PostgresDomainUnitOfWork(DomainUnitOfWork):
    """A Postgres specific unit of work."""

    _realm_codec_registry: Final[RealmCodecRegistry]
    _connection: Final[AsyncConnection]
    _metadata: Final[MetaData]
    _entity_repository_factories: Final[
        dict[type[Entity], type[PostgresEntityRepository[Entity]]]
    ]
    _record_repository_factories: Final[
        dict[type[Record], type[PostgresRecordRepository[Record, object]]]
    ]
    _repository_factories: Final[dict[type[Repository], type[PostgresRepository]]]
    _removal_hooks: Final[Sequence[RemovalHook]]

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
        entity_repository_factories: dict[
            type[Entity], type[PostgresEntityRepository[Entity]]
        ],
        record_repository_factories: dict[
            type[Record], type[PostgresRecordRepository[Record, object]]
        ],
        repository_factories: dict[type[Repository], type[PostgresRepository]],
        removal_hooks: Sequence[RemovalHook] = (),
    ) -> None:
        """Constructor."""
        self._realm_codec_registry = realm_codec_registry
        self._connection = connection
        self._metadata = metadata
        self._entity_repository_factories = entity_repository_factories
        self._record_repository_factories = record_repository_factories
        self._repository_factories = repository_factories
        self._removal_hooks = removal_hooks

    def __enter__(self) -> "PostgresDomainUnitOfWork":
        """Enter the context."""
        return self

    def __exit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc_val: BaseException | None,
        _exc_tb: TracebackType | None,
    ) -> None:
        """Exit context."""

    async def _entity_removed(self, ctx: DomainContext, entity: Entity) -> None:
        """Run the removal hooks for an entity just removed."""
        for hook in self._removal_hooks:
            await hook.entity_removed(ctx, self, entity)

    def _watch_removals(self, repository: object) -> None:
        """Have the hooks hear of the entities a repository removes."""
        if self._removal_hooks and isinstance(repository, PostgresEntityRepository):
            repository.report_removals_to(self._entity_removed)

    def get(self, repository_type: type[_RepositoryT]) -> _RepositoryT:
        """Retrieve a repository."""
        if repository_type not in self._repository_factories:
            raise ValueError(f"No repository for type: {repository_type}")

        factory = self._repository_factories[repository_type]

        repository = factory(
            self._realm_codec_registry, self._connection, self._metadata
        )
        self._watch_removals(repository)

        return cast(_RepositoryT, repository)

    @overload
    def get_for(
        self, entity_type: type[_RootEntityT]
    ) -> RootEntityRepository[_RootEntityT]: ...

    @overload
    def get_for(
        self, entity_type: type[_StubEntityT]
    ) -> StubEntityRepository[_StubEntityT]: ...

    @overload
    def get_for(
        self, entity_type: type[_TrunkEntityT]
    ) -> TrunkEntityRepository[_TrunkEntityT]: ...

    @overload
    def get_for(
        self, entity_type: type[_CrownEntityT]
    ) -> CrownEntityRepository[_CrownEntityT]: ...

    def get_for(
        self,
        entity_type: (
            type[_RootEntityT]
            | type[_StubEntityT]
            | type[_TrunkEntityT]
            | type[_CrownEntityT]
        ),
    ) -> (
        RootEntityRepository[_RootEntityT]
        | StubEntityRepository[_StubEntityT]
        | TrunkEntityRepository[_TrunkEntityT]
        | CrownEntityRepository[_CrownEntityT]
    ):
        """Return a repository for a particular entity."""
        if entity_type not in self._entity_repository_factories:
            raise ValueError(f"No repository for entity type: {entity_type}")
        factory = self._entity_repository_factories[entity_type]

        repository = factory(
            self._realm_codec_registry, self._connection, self._metadata
        )
        self._watch_removals(repository)

        if issubclass(entity_type, RootEntity):
            return cast(
                RootEntityRepository[_RootEntityT],
                repository,
            )
        if issubclass(entity_type, StubEntity):
            return cast(
                StubEntityRepository[_StubEntityT],
                repository,
            )
        if issubclass(entity_type, TrunkEntity):
            return cast(
                TrunkEntityRepository[_TrunkEntityT],
                repository,
            )
        if issubclass(entity_type, CrownEntity):
            return cast(
                CrownEntityRepository[_CrownEntityT],
                repository,
            )

    def get_for_record(
        self, record_type: type[_RecordT]
    ) -> RecordRepository[_RecordT, object]:
        """Return a repository for a particular record."""
        if record_type not in self._record_repository_factories:
            raise ValueError(f"No repository for record type: {record_type}")
        factory = self._record_repository_factories[record_type]

        repository = factory(
            self._realm_codec_registry, self._connection, self._metadata
        )

        return cast(RecordRepository[_RecordT, object], repository)


class _StandardPostgresRootEntityRepository(
    PostgresRootEntityRepository[_RootEntityT],
    RootEntityRepository[_RootEntityT],
    Generic[_RootEntityT],
):
    """A standard repository for root entities."""

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
        the_type: type[_RootEntityT],
    ) -> None:
        """Constructor."""
        super().__init__(
            realm_codec_registry, connection, metadata, entity_type=the_type
        )


class _StandardPostgresStubEntityRepository(
    PostgresStubEntityRepository[_StubEntityT],
    StubEntityRepository[_StubEntityT],
    Generic[_StubEntityT],
):
    """A standard repository for stub entities."""

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
        the_type: type[_StubEntityT],
    ) -> None:
        """Constructor."""
        super().__init__(
            realm_codec_registry, connection, metadata, entity_type=the_type
        )


class _StandardPostgresTrunkEntityRepository(
    PostgresTrunkEntityRepository[_TrunkEntityT],
    TrunkEntityRepository[_TrunkEntityT],
    Generic[_TrunkEntityT],
):
    """A standard repository for trunk entities."""

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
        the_type: type[_TrunkEntityT],
    ) -> None:
        """Constructor."""
        super().__init__(
            realm_codec_registry, connection, metadata, entity_type=the_type
        )


class _StandardPostgresCrownEntityRepository(
    PostgresCrownEntityRepository[_CrownEntityT],
    CrownEntityRepository[_CrownEntityT],
    Generic[_CrownEntityT],
):
    """A standard repository for crown entities."""

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
        the_type: type[_CrownEntityT],
    ) -> None:
        """Constructor."""
        super().__init__(
            realm_codec_registry, connection, metadata, entity_type=the_type
        )


class PostgresDomainStorageEngine(DomainStorageEngine):
    """An Postgres specific engine."""

    _realm_codec_registry: Final[RealmCodecRegistry]
    _sql_engine: Final[AsyncEngine]
    _metadata: Final[MetaData]
    _entity_repository_factories: Final[
        dict[type[Entity], type[PostgresEntityRepository[Entity]]]
    ]
    _record_repository_factories: Final[
        dict[type[Record], type[PostgresRecordRepository[Record, object]]]
    ]
    _repository_factories: Final[dict[type[Repository], type[PostgresRepository]]]
    _removal_hooks: Final[tuple[RemovalHook, ...]]

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: PostgresConnection,
        entity_repository_factories: dict[
            type[Entity], type[PostgresEntityRepository[Entity]]
        ],
        record_repository_factories: dict[
            type[Record], type[PostgresRecordRepository[Record, object]]
        ],
        repository_factories: dict[type[Repository], type[PostgresRepository]],
        removal_hooks: Sequence[RemovalHook] = (),
    ) -> None:
        """Constructor."""
        self._realm_codec_registry = realm_codec_registry
        self._sql_engine = connection.sql_engine
        self._metadata = MetaData()
        self._entity_repository_factories = entity_repository_factories
        self._record_repository_factories = record_repository_factories
        self._repository_factories = repository_factories
        self._removal_hooks = tuple(removal_hooks)

    async def initialize(self) -> None:
        """Initialize the storage engine."""
        async with self._sql_engine.connect() as conn:
            await conn.run_sync(self._metadata.reflect)

    @staticmethod
    def build_from_module_root(
        realm_codec_registry: RealmCodecRegistry,
        connection: PostgresConnection,
        *module_roots: ModuleType,
    ) -> "PostgresDomainStorageEngine":
        """Build a unit of work from module roots."""

        def figure_out_entity(the_type: type[Repository]) -> type[Entity] | None:
            """Figure out the entity type from the repository type."""
            if not hasattr(the_type, "__orig_bases__"):
                return None

            for base in the_type.__orig_bases__:
                base_args = get_args(base)
                if len(base_args) == 0:
                    continue
                for base_arg in base_args:
                    if isinstance(base_arg, type) and issubclass(base_arg, Entity):
                        return base_arg

                origin_base = cast(type | GenericAlias, get_origin(base))
                if origin_base != base:
                    possible_concept_type = figure_out_entity(
                        cast(type, origin_base)
                    )  # We know better!
                    if possible_concept_type is not None:
                        return possible_concept_type

            return None

        def figure_out_record(the_type: type[Repository]) -> type[Record] | None:
            """Figure out the entity type from the repository type."""
            if not hasattr(the_type, "__orig_bases__"):
                return None

            for base in the_type.__orig_bases__:
                base_args = get_args(base)
                if len(base_args) == 0:
                    continue
                for base_arg in base_args:
                    if isinstance(base_arg, type) and issubclass(base_arg, Record):
                        return base_arg

                origin_base = cast(type | GenericAlias, get_origin(base))
                if origin_base != base:
                    possible_concept_type = figure_out_record(
                        cast(type, origin_base)
                    )  # We know better!
                    if possible_concept_type is not None:
                        return possible_concept_type

            return None

        def figure_out_abstract_entity_repository(
            the_type: type[Repository],
        ) -> type[EntityRepository[Entity]] | None:
            """Figure out the abstract repository type from the repository type."""
            if not hasattr(the_type, "__orig_bases__"):
                return None

            for base in the_type.__orig_bases__:
                if not isinstance(base, type):
                    continue
                if not issubclass(base, Repository):
                    continue
                if not issubclass(base, EntityRepository):
                    continue
                return base  # A hack, we might be finding it too fast!

            return None

        def figure_out_abstract_record_repository(
            the_type: type[Repository],
        ) -> type[RecordRepository[Record, object]] | None:
            """Figure out the abstract repository type from the repository type."""
            if not hasattr(the_type, "__orig_bases__"):
                return None

            for base in the_type.__orig_bases__:
                if not isinstance(base, type):
                    continue
                if not issubclass(base, Repository):
                    continue
                if not issubclass(base, RecordRepository):
                    continue
                return base  # A hack, we might be finding it too fast!

            return None

        def figure_out_abstract_repository(
            the_type: type[Repository],
        ) -> type[Repository] | None:
            """Figure out the abstract repository type from the repository type."""
            for base in the_type.mro()[1:]:
                if not issubclass(base, Repository):
                    continue
                return base  # A hack, we might be finding it too fast!

            return None

        def extract_entity_repositories(
            the_module: ModuleType,
        ) -> Iterator[
            tuple[
                type[Entity],
                type[EntityRepository[Entity]],
                type[PostgresEntityRepository[Entity]],
            ]
        ]:
            """Extract all entity repositories from a module."""
            for _name, obj in the_module.__dict__.items():
                if not isinstance(obj, type):
                    continue
                if not issubclass(obj, Repository):
                    continue
                if not issubclass(obj, EntityRepository):
                    continue
                if not issubclass(obj, PostgresEntityRepository):
                    continue

                if obj.__module__ != the_module.__name__:
                    # This is an import, and not a definition!
                    continue

                if not hasattr(obj, "__parameters__") or not hasattr(
                    obj.__parameters__, "__len__"
                ):
                    continue

                if len(obj.__parameters__) > 0:  # type: ignore
                    # This is not a concret type and we can move on
                    continue

                entity_type = figure_out_entity(cast(type, obj))
                if entity_type is None:
                    raise Exception(
                        f"Could not figure out entity type for repository: {obj}"
                    )

                abstract_repository_type = figure_out_abstract_entity_repository(
                    cast(type, obj)
                )
                if abstract_repository_type is None:
                    raise Exception(
                        f"Could not figure out abstract repository type for repository: {obj}"
                    )

                yield entity_type, abstract_repository_type, obj

        def extract_record_repositories(
            the_module: ModuleType,
        ) -> Iterator[
            tuple[
                type[Record],
                type[RecordRepository[Record, object]],
                type[PostgresRecordRepository[Record, object]],
            ]
        ]:
            """Extract all record repositories from a module."""
            for _name, obj in the_module.__dict__.items():
                if not isinstance(obj, type):
                    continue
                if not issubclass(obj, Repository):
                    continue
                if not issubclass(obj, RecordRepository):
                    continue
                if not issubclass(obj, PostgresRecordRepository):
                    continue

                if obj.__module__ != the_module.__name__:
                    # This is an import, and not a definition!
                    continue

                if not hasattr(obj, "__parameters__") or not hasattr(
                    obj.__parameters__, "__len__"
                ):
                    continue

                if len(obj.__parameters__) > 0:  # type: ignore
                    # This is not a concret type and we can move on
                    continue

                record_type = figure_out_record(cast(type, obj))
                if record_type is None:
                    raise Exception(
                        f"Could not figure out record type for repository: {obj}"
                    )

                abstract_repository_type = figure_out_abstract_record_repository(
                    cast(type, obj)
                )

                if abstract_repository_type is None:
                    raise Exception(
                        f"Could not figure out abstract repository type for repository: {obj}"
                    )

                yield record_type, abstract_repository_type, obj

        def extract_repositories(
            the_module: ModuleType,
        ) -> Iterator[tuple[type[Repository], type[PostgresRepository]]]:
            """Extract all repositories from a module."""
            for _name, obj in the_module.__dict__.items():
                if not isinstance(obj, type):
                    continue
                if not issubclass(obj, Repository):
                    continue
                if not issubclass(obj, PostgresRepository):
                    continue

                if obj.__module__ != the_module.__name__:
                    # This is an import, and not a definition!
                    continue

                abstract_repository_type = figure_out_abstract_repository(
                    cast(type, obj)
                )
                if abstract_repository_type is None:
                    raise Exception(
                        f"Could not figure out abstract repository type for repository: {obj}"
                    )
                yield abstract_repository_type, obj

        def extract_entities(
            the_module: ModuleType,
        ) -> Iterator[type[Entity]]:
            for _name, obj in the_module.__dict__.items():
                if not (isinstance(obj, type) and issubclass(obj, Entity)):
                    continue

                if obj.__module__ != the_module.__name__:
                    # This is an import, and not a definition!
                    continue

                yield obj

        def extract_removal_hooks(
            the_module: ModuleType,
        ) -> Iterator[RemovalHook]:
            """Build the removal hooks a module defines."""
            for _name, obj in the_module.__dict__.items():
                if not (isinstance(obj, type) and issubclass(obj, RemovalHook)):
                    continue
                if obj.__module__ != the_module.__name__:
                    # This is an import, and not a definition!
                    continue
                if inspect.isabstract(obj):
                    continue
                yield obj()

        entity_repository_factories = {}
        record_repository_factories = {}
        removal_hooks: list[RemovalHook] = []
        repository_factories: dict[type[Repository], type[PostgresRepository]] = {}

        all_modules = find_all_modules(*module_roots)

        for m in all_modules:
            # extract all entity repositories
            for (
                entity_type,
                abstract_entity_repository_type,
                concrete_entity_repository_type,
            ) in extract_entity_repositories(m):
                if entity_type in entity_repository_factories:
                    raise Exception(
                        f"Entity type {entity_type} already has a repository"
                    )
                entity_repository_factories[entity_type] = (
                    concrete_entity_repository_type
                )
                if abstract_entity_repository_type in repository_factories:
                    raise Exception(
                        f"Abstract repository type {abstract_entity_repository_type} already has a repository"
                    )
                repository_factories[abstract_entity_repository_type] = (
                    concrete_entity_repository_type
                )

            # extract all record repositories
            for (
                record_type,
                abstract_record_repository_type,
                concrete_record_repository_type,
            ) in extract_record_repositories(m):
                if record_type in record_repository_factories:
                    raise Exception(
                        f"Record type {record_type} already has a repository"
                    )
                record_repository_factories[record_type] = (
                    concrete_record_repository_type
                )
                if abstract_record_repository_type in repository_factories:
                    raise Exception(
                        f"Abstract repository type {abstract_record_repository_type} already has a repository"
                    )
                repository_factories[abstract_record_repository_type] = (
                    concrete_record_repository_type
                )

            removal_hooks.extend(extract_removal_hooks(m))

            # extract all random repositories
            for (
                abstract_repository_type,
                concrete_repository_type,
            ) in extract_repositories(m):
                if abstract_repository_type in repository_factories:
                    continue
                repository_factories[abstract_repository_type] = (
                    concrete_repository_type
                )

        for m in all_modules:
            # look at all entities and build repositories for them
            for entity_type in extract_entities(m):
                if entity_type in entity_repository_factories:
                    continue
                if issubclass(entity_type, RootEntity):
                    entity_repository_factories[entity_type] = type(
                        f"_StandardPostgresRootEntityRepository_{entity_type.__name__}",
                        (_StandardPostgresRootEntityRepository,),
                        {"__init__": _generic_root_init(entity_type)},
                    )
                elif issubclass(entity_type, StubEntity):
                    entity_repository_factories[entity_type] = type(
                        f"_StandardPostgresStubEntityRepository_{entity_type.__name__}",
                        (_StandardPostgresStubEntityRepository,),
                        {"__init__": _generic_stub_init(entity_type)},
                    )
                elif issubclass(entity_type, TrunkEntity):
                    entity_repository_factories[entity_type] = type(
                        f"_StandardPostgresTrunkEntityRepository_{entity_type.__name__}",
                        (_StandardPostgresTrunkEntityRepository,),
                        {"__init__": _generic_trunk_init(entity_type)},
                    )
                elif issubclass(entity_type, CrownEntity):
                    entity_repository_factories[entity_type] = type(
                        f"_StandardPostgresCrownEntityRepository_{entity_type.__name__}",
                        (_StandardPostgresCrownEntityRepository,),
                        {"__init__": _generic_crown_init(entity_type)},
                    )
                else:
                    raise Exception(f"Unknown entity type: {entity_type}")

        return PostgresDomainStorageEngine(
            realm_codec_registry,
            connection,
            entity_repository_factories,
            record_repository_factories,
            repository_factories,
            removal_hooks,
        )

    @asynccontextmanager
    async def get_unit_of_work(self) -> AsyncIterator[DomainUnitOfWork]:
        """Get the unit of work."""
        async with self._sql_engine.begin() as connection:
            yield PostgresDomainUnitOfWork(
                realm_codec_registry=self._realm_codec_registry,
                connection=connection,
                metadata=self._metadata,
                entity_repository_factories=self._entity_repository_factories,
                record_repository_factories=self._record_repository_factories,
                repository_factories=self._repository_factories,
                removal_hooks=self._removal_hooks,
            )


def _generic_root_init(
    entity_type: type[_RootEntityT],
) -> Callable[
    [
        _StandardPostgresRootEntityRepository[_RootEntityT],
        RealmCodecRegistry,
        AsyncConnection,
        MetaData,
    ],
    None,
]:
    """Generic constructor for root entities."""
    return lambda self, realm_codec_registry, connection, metadata: super(
        _StandardPostgresRootEntityRepository, self
    ).__init__(realm_codec_registry, connection, metadata, entity_type=entity_type)


def _generic_stub_init(
    entity_type: type[_StubEntityT],
) -> Callable[
    [
        _StandardPostgresStubEntityRepository[_StubEntityT],
        RealmCodecRegistry,
        AsyncConnection,
        MetaData,
    ],
    None,
]:
    """Generic constructor for stub entities."""
    return lambda self, realm_codec_registry, connection, metadata: super(
        _StandardPostgresStubEntityRepository, self
    ).__init__(realm_codec_registry, connection, metadata, entity_type=entity_type)


def _generic_trunk_init(
    entity_type: type[_TrunkEntityT],
) -> Callable[
    [
        _StandardPostgresTrunkEntityRepository[_TrunkEntityT],
        RealmCodecRegistry,
        AsyncConnection,
        MetaData,
    ],
    None,
]:
    """Generic constructor for trunk entities."""
    return lambda self, realm_codec_registry, connection, metadata: super(
        _StandardPostgresTrunkEntityRepository, self
    ).__init__(realm_codec_registry, connection, metadata, entity_type=entity_type)


def _generic_crown_init(
    entity_type: type[_CrownEntityT],
) -> Callable[
    [
        _StandardPostgresCrownEntityRepository[_CrownEntityT],
        RealmCodecRegistry,
        AsyncConnection,
        MetaData,
    ],
    None,
]:
    """Generic constructor for crown entities."""
    return lambda self, realm_codec_registry, connection, metadata: super(
        _StandardPostgresCrownEntityRepository, self
    ).__init__(realm_codec_registry, connection, metadata, entity_type=entity_type)
