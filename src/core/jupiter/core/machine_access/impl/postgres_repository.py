"""PostgreSQL variant — see `sqlite_repository.py` for SQLite."""

from jupiter.core.machine_access.domain import (
    MachineAccessDomain,
    MachineAccessDomainRepository,
)
from jupiter.framework.realm.realm import RealmCodecRegistry
from jupiter.framework.storage.postgres.repository import PostgresTrunkEntityRepository
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import AsyncConnection


class PostgresMachineAccessDomainRepository(
    PostgresTrunkEntityRepository[MachineAccessDomain], MachineAccessDomainRepository
):
    """PostgreSQL variant of the machine access domain repository."""

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(realm_codec_registry, connection, metadata)
