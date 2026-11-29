"""PostgreSQL variant — see `sqlite_repository.py` for SQLite."""

from jupiter.core.licensing.domain import LicenseDomain, LicenseDomainRepository
from jupiter.core.licensing.license import (
    License,
    LicenseAlreadyExistsError,
    LicenseNotFoundError,
    LicenseRepository,
)
from jupiter.core.licensing.license_holder_kind import LicenseHolderKind
from jupiter.core.licensing.license_status import LicenseStatus
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.realm.realm import RealmCodecRegistry
from jupiter.framework.storage.postgres.repository import (
    PostgresLeafEntityRepository,
    PostgresTrunkEntityRepository,
)
from sqlalchemy import MetaData, select
from sqlalchemy.ext.asyncio import AsyncConnection


class PostgresLicenseDomainRepository(
    PostgresTrunkEntityRepository[LicenseDomain], LicenseDomainRepository
):
    """PostgreSQL variant of the license domain repository."""

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(realm_codec_registry, connection, metadata)


class PostgresLicenseRepository(
    PostgresLeafEntityRepository[License], LicenseRepository
):
    """PostgreSQL variant of the license repository."""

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
            already_exists_err_cls=LicenseAlreadyExistsError,
            not_found_err_cls=LicenseNotFoundError,
        )

    async def find_newest_active(
        self,
        holder_kind: LicenseHolderKind,
        license_domain_ref_id: EntityId | None = None,
    ) -> License | None:
        """The newest active license for a kind of holder, if there is one."""
        query_stmt = (
            select(self._table)
            .where(self._table.c.holder_kind == holder_kind.value)
            .where(self._table.c.status == LicenseStatus.ACTIVE.value)
            .where(self._table.c.archived.is_(False))
        )
        if license_domain_ref_id is not None:
            query_stmt = query_stmt.where(
                self._table.c.license_domain_ref_id == license_domain_ref_id.as_int()
            )
        query_stmt = query_stmt.order_by(
            self._table.c.created_time.desc(), self._table.c.ref_id.desc()
        ).limit(1)
        result = (await self._connection.execute(query_stmt)).first()
        return None if result is None else self._row_to_entity(result)
