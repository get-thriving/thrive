"""PostgreSQL storage engine generation code."""

from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from types import ModuleType, TracebackType
from typing import (
    Final,
    Generic,
    TypeVar,
    cast,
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
from jupiter.framework.storage.discovery import find_repositories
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
    RecordRepository,
    Repository,
    RootEntityRepository,
    StubEntityRepository,
    TrunkEntityRepository,
)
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


class _StandardPostgresStubEntityRepository(
    PostgresStubEntityRepository[_StubEntityT],
    StubEntityRepository[_StubEntityT],
    Generic[_StubEntityT],
):
    """A standard repository for stub entities."""


class _StandardPostgresTrunkEntityRepository(
    PostgresTrunkEntityRepository[_TrunkEntityT],
    TrunkEntityRepository[_TrunkEntityT],
    Generic[_TrunkEntityT],
):
    """A standard repository for trunk entities."""


class _StandardPostgresCrownEntityRepository(
    PostgresCrownEntityRepository[_CrownEntityT],
    CrownEntityRepository[_CrownEntityT],
    Generic[_CrownEntityT],
):
    """A standard repository for crown entities."""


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
        found = find_repositories(
            module_roots,
            entity_repository_base=PostgresEntityRepository,
            record_repository_base=PostgresRecordRepository,
            repository_base=PostgresRepository,
            standard_entity_repositories=(
                (RootEntity, _StandardPostgresRootEntityRepository),
                (StubEntity, _StandardPostgresStubEntityRepository),
                (TrunkEntity, _StandardPostgresTrunkEntityRepository),
                (CrownEntity, _StandardPostgresCrownEntityRepository),
            ),
        )
        return PostgresDomainStorageEngine(
            realm_codec_registry,
            connection,
            found.entity_repository_factories,
            found.record_repository_factories,
            found.repository_factories,
            found.removal_hooks,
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
