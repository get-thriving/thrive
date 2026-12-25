"""Tests for the licenses a new user starts with."""

import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import Any, cast

import jupiter.core
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.impl.sqlite_repository import (
    SqliteLicenseDomainRepository,
    SqliteLicenseRepository,
)
from jupiter.core.licensing.license import (
    INITIAL_INSTANCE_LICENSE_SEATS,
    INITIAL_LICENSE_DAYS,
    License,
    LicenseRepository,
)
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.service.set_up_user_licensing import (
    SetUpUserLicensingService,
)
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.licensing.status import LicenseStatus
from jupiter.core.testing.world import World
from jupiter.core.users.impl.sqlite_repository import SqliteUserRepository
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.context import DomainContext
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.storage.repository import DomainUnitOfWork
from pydantic_core import to_jsonable_python
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import create_async_engine

_NOW = Timestamp.from_unix_timestamp(1_800_000_000)
_CTX = DomainContext(
    trace_id=TraceId.new(),
    mutation_id=MutationId.new(),
    event_source="test",
    action_timestamp=_NOW,
    _context_str="test",
)


async def _newest(
    licenses: LicenseRepository,
    kind: LicenseHolderKind,
    license_domain_ref_id: EntityId | None = None,
) -> License | None:
    """The newest active license for a kind of holder, if any."""
    found = await licenses.find_all_for_holder(
        kind, license_domain_ref_id, only_active=True
    )
    return found[0] if len(found) > 0 else None


@asynccontextmanager
async def _uow_and_licenses() -> (
    AsyncIterator[tuple[DomainUnitOfWork, SqliteLicenseRepository]]
):
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        json_serializer=lambda *a, **kw: json.dumps(to_jsonable_python(*a, **kw)),
    )
    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(jupiter.core)
    metadata = MetaData()
    async with engine.begin() as connection:
        # Only for the table the license domains point at.
        SqliteUserRepository(registry, connection, metadata)
        domains = SqliteLicenseDomainRepository(registry, connection, metadata)
        licenses = SqliteLicenseRepository(registry, connection, metadata)
        await connection.run_sync(metadata.create_all)
        by_entity: dict[Any, Any] = {LicenseDomain: domains, License: licenses}
        uow = cast(
            DomainUnitOfWork,
            SimpleNamespace(
                get=lambda repo_type: (
                    licenses if repo_type is LicenseRepository else None
                ),
                get_for=lambda entity_type: by_entity[entity_type],
            ),
        )
        yield uow, licenses
    await engine.dispose()


def test_the_first_user_gets_a_license_for_themselves_and_one_for_the_instance() -> (
    None
):
    """Both are for 30 days from now, unsigned, with no grace."""

    async def go() -> list[License]:
        async with _uow_and_licenses() as (uow, licenses):
            domain = await SetUpUserLicensingService().do_it(_CTX, uow, EntityId("1"))
            return [
                found
                for kind in LicenseHolderKind
                if (
                    found := await _newest(
                        licenses,
                        kind,
                        domain.ref_id if kind == LicenseHolderKind.USER else None,
                    )
                )
                is not None
            ]

    found = asyncio.run(go())

    by_kind = {lic.holder_kind: lic for lic in found}
    assert set(by_kind) == {LicenseHolderKind.USER, LicenseHolderKind.INSTANCE}
    for lic in found:
        assert lic.source == LicenseSource.INITIAL
        assert lic.status == LicenseStatus.ACTIVE
        assert lic.starts_at == _NOW
        assert lic.ends_at == _NOW.add_minutes(INITIAL_LICENSE_DAYS * 24 * 60)
        assert lic.grace_days.the_days == 0
        assert lic.token is None
        assert lic.kid is None
    assert by_kind[LicenseHolderKind.USER].channel == LicenseChannel.HOSTED
    assert by_kind[LicenseHolderKind.USER].seats == LicenseSeats(1)
    assert by_kind[LicenseHolderKind.INSTANCE].channel == LicenseChannel.SELF_HOSTED
    assert by_kind[LicenseHolderKind.INSTANCE].seats == LicenseSeats(
        INITIAL_INSTANCE_LICENSE_SEATS
    )


def test_later_users_get_only_their_own_so_the_instance_does_not_start_over() -> None:
    """Someone joining an instance later does not extend the instance's license."""

    async def go() -> tuple[License | None, License | None, EntityId]:
        async with _uow_and_licenses() as (uow, licenses):
            service = SetUpUserLicensingService()
            await service.do_it(_CTX, uow, EntityId("1"))
            first_instance = await _newest(licenses, LicenseHolderKind.INSTANCE)
            second_domain = await service.do_it(_CTX, uow, EntityId("2"))
            return (
                first_instance,
                await _newest(licenses, LicenseHolderKind.INSTANCE),
                second_domain.ref_id,
            )

    first_instance, instance_now, _ = asyncio.run(go())

    assert first_instance is not None
    assert instance_now is not None
    assert instance_now.ref_id == first_instance.ref_id


async def test_initial_licenses_add_no_second_instance_license(world: World) -> None:
    """A domain that gets them again has a new license of its own, and no more."""
    async with world.uow() as uow:
        domain = await uow.get_for(LicenseDomain).load_by_parent(world.user_ref_id)
        await SetUpUserLicensingService().issue_initial_licenses(
            world.domain_context(), uow, domain.ref_id
        )
        found = await uow.get_for(License).find_all(domain.ref_id)

    kinds = sorted(held.holder_kind.value for held in found)
    assert kinds == ["instance", "user", "user"]
