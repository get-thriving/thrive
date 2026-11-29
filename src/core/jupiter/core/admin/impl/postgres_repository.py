"""PostgreSQL variant — see `sqlite_repository.py` for SQLite."""

from jupiter.core.admin.domain import AdminDomain, AdminDomainRepository
from jupiter.core.admin.invite import (
    Invite,
    InviteAlreadyExistsError,
    InviteNotFoundError,
    InviteRepository,
)
from jupiter.core.admin.invite_external_id import InviteExternalId
from jupiter.framework.realm.realm import RealmCodecRegistry
from jupiter.framework.storage.postgres.repository import (
    PostgresLeafEntityRepository,
    PostgresTrunkEntityRepository,
)
from sqlalchemy import MetaData, select
from sqlalchemy.ext.asyncio import AsyncConnection


class PostgresAdminDomainRepository(
    PostgresTrunkEntityRepository[AdminDomain], AdminDomainRepository
):
    """PostgreSQL variant of the admin domain repository."""

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(realm_codec_registry, connection, metadata)


class PostgresInviteRepository(PostgresLeafEntityRepository[Invite], InviteRepository):
    """PostgreSQL variant of the invite repository."""

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(
            realm_codec_registry,
            connection,
            metadata,
            already_exists_err_cls=InviteAlreadyExistsError,
            not_found_err_cls=InviteNotFoundError,
        )

    async def load_by_external_id(
        self, external_id: InviteExternalId, allow_archived: bool = False
    ) -> Invite:
        """Load the invite a link carries the id of."""
        query_stmt = select(self._table).where(
            self._table.c.external_id == str(external_id)
        )
        if not allow_archived:
            query_stmt = query_stmt.where(self._table.c.archived.is_(False))
        result = (await self._connection.execute(query_stmt)).first()
        if result is None:
            raise InviteNotFoundError("This invite does not exist")
        return self._row_to_entity(result)
