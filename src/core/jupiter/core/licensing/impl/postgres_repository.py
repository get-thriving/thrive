"""PostgreSQL variant — see `sqlite_repository.py` for SQLite."""

from jupiter.core.licensing.domain import LicenseDomain, LicenseDomainRepository
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.license import (
    License,
    LicenseAlreadyExistsError,
    LicenseNotFoundError,
    LicenseRepository,
)
from jupiter.core.licensing.status import LicenseStatus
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

    async def find_all_for_holder(
        self,
        holder_kind: LicenseHolderKind,
        license_domain_ref_id: EntityId | None = None,
        *,
        only_active: bool = False,
    ) -> list[License]:
        """The licenses for a kind of holder, newest first."""
        query_stmt = (
            select(self._table)
            .where(self._table.c.holder_kind == holder_kind.value)
            .where(self._table.c.archived.is_(False))
        )
        if only_active:
            query_stmt = query_stmt.where(
                self._table.c.status == LicenseStatus.ACTIVE.value
            )
        if license_domain_ref_id is not None:
            query_stmt = query_stmt.where(
                self._table.c.license_domain_ref_id == license_domain_ref_id.as_int()
            )
        query_stmt = query_stmt.order_by(
            self._table.c.created_time.desc(), self._table.c.ref_id.desc()
        )
        results = (await self._connection.execute(query_stmt)).all()
        return [self._row_to_entity(result) for result in results]

    async def find_by_jti(self, jti: LicenseJti) -> License | None:
        """The license with this `jti`, if there is one."""
        query_stmt = select(self._table).where(self._table.c.jti == str(jti))
        result = (await self._connection.execute(query_stmt)).first()
        return None if result is None else self._row_to_entity(result)
