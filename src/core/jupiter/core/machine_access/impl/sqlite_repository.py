"""The SQLite based machine access domain repository."""

from jupiter.core.machine_access.domain import (
    MachineAccessDomain,
    MachineAccessDomainRepository,
)
from jupiter.framework.realm.realm import RealmCodecRegistry
from jupiter.framework.storage.sqlite.repository import SqliteTrunkEntityRepository
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import AsyncConnection


class SqliteMachineAccessDomainRepository(
    SqliteTrunkEntityRepository[MachineAccessDomain], MachineAccessDomainRepository
):
    """The SQLite based machine access domain repository."""

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(realm_codec_registry, connection, metadata)
