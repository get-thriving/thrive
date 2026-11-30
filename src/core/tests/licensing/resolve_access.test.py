"""Tests for working out where a user stands with their license.

They run against real repositories over an in-memory SQLite database, so that
the queries that find the license in force are the ones that ship.
"""

import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, cast

import jupiter.core
import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.features import UserFeatureFlagsControls
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.access import Access
from jupiter.core.licensing.access_state import AccessState
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.grace_days import LicenseGraceDays
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.impl.sqlite_repository import (
    SqliteLicenseDomainRepository,
    SqliteLicenseRepository,
)
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.service.resolve_access import ResolveAccessService
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.core.users.impl.sqlite_repository import SqliteUserRepository
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User, UserRepository
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.context import DomainContext
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.storage.repository import DomainUnitOfWork
from pydantic_core import to_jsonable_python
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import create_async_engine

_INSTANCES = [Hosting.SELF_HOSTED, Hosting.LOCAL]

_NOW = Timestamp.from_unix_timestamp(1_800_000_000)


def _days(days: float, from_time: Timestamp = _NOW) -> Timestamp:
    """The time this many days from the given time, which can be negative."""
    return from_time.add_minutes(int(days * 24 * 60))


def _ctx(at: Timestamp) -> DomainContext:
    return DomainContext(
        trace_id=TraceId.new(),
        mutation_id=MutationId.new(),
        event_source="test",
        action_timestamp=at,
        _context_str="test",
    )


@dataclass
class _World:
    """A database with the repositories licensing needs."""

    uow: DomainUnitOfWork
    users: SqliteUserRepository
    domains: SqliteLicenseDomainRepository
    licenses: SqliteLicenseRepository
    _serial: int = 0

    async def user(
        self,
        created_days_ago: float,
        *,
        archived: bool = False,
        app_store_review: bool = False,
    ) -> User:
        """A user, who signed up some days before the test's now, with a domain."""
        self._serial += 1
        ctx = _ctx(_days(-created_days_ago))
        if app_store_review:
            user = User.new_app_store_review_user(
                ctx=ctx,
                role=UserRole.STANDARD,
                email_address=EmailAddress(f"user{self._serial}@example.com"),
                name=UserName("Ada"),
                feature_flag_controls=UserFeatureFlagsControls(controls={}),
            )
        else:
            user = User.new_standard_user_local(
                ctx=ctx,
                role=UserRole.STANDARD,
                email_address=EmailAddress(f"user{self._serial}@example.com"),
                name=UserName("Ada"),
                feature_flag_controls=UserFeatureFlagsControls(controls={}),
                feature_flags={},
                verified=True,
            )
        user = await self.users.create(user)
        await self.domains.create(
            LicenseDomain.new_license_domain(ctx=ctx, user_ref_id=user.ref_id)
        )
        if archived:
            user = await self.users.save(
                user.mark_archived(_ctx(_NOW), JupiterArchivalReason.USER)
            )
        return user

    async def license(
        self,
        owner: User,
        *,
        holder_kind: LicenseHolderKind = LicenseHolderKind.INSTANCE,
        starts_days: float = -10,
        ends_days: float = 355,
        grace_days: int = 30,
        seats: int = 5,
        installed_days_ago: float = 10,
        licensee: str | None = "The Smiths",
    ) -> License:
        """Install a license under the owner's license domain."""
        domain = await self.domains.load_by_parent(owner.ref_id)
        hosted = holder_kind == LicenseHolderKind.USER
        return await self.licenses.create(
            License.new_license(
                ctx=_ctx(_days(-installed_days_ago)),
                license_domain_ref_id=domain.ref_id,
                holder_kind=holder_kind,
                channel=(
                    LicenseChannel.HOSTED if hosted else LicenseChannel.SELF_HOSTED
                ),
                source=LicenseSource.MANUAL,
                seats=LicenseSeats(seats),
                starts_at=_days(starts_days),
                ends_at=_days(ends_days),
                grace_days=LicenseGraceDays(grace_days),
                token=LicenseTokenText("header.payload.signature"),
                jti=LicenseJti.new_jti(),
                kid=LicenseKid("dev-1"),
                licensee_name=None if licensee is None else LicenseeName(licensee),
                licensee_email=None,
            )
        )

    async def initial(
        self, owner: User, holder_kind: LicenseHolderKind, days_ago: float
    ) -> License:
        """Give the owner's license domain the license it starts with."""
        domain = await self.domains.load_by_parent(owner.ref_id)
        return await self.licenses.create(
            License.new_initial_license(
                ctx=_ctx(_days(-days_ago)),
                license_domain_ref_id=domain.ref_id,
                holder_kind=holder_kind,
            )
        )

    async def supersede(self, lic: License) -> License:
        """Mark a license as superseded."""
        return await self.licenses.save(lic.supersede(_ctx(_NOW)))

    async def revoke(self, lic: License) -> License:
        """Mark a license as revoked."""
        return await self.licenses.save(lic.revoke(_ctx(_NOW)))


@asynccontextmanager
async def _world() -> AsyncIterator[_World]:
    # As the engines that ship do, so that events with timestamps can be stored.
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        json_serializer=lambda *a, **kw: json.dumps(to_jsonable_python(*a, **kw)),
    )
    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(jupiter.core)
    metadata = MetaData()
    async with engine.begin() as connection:
        users = SqliteUserRepository(registry, connection, metadata)
        domains = SqliteLicenseDomainRepository(registry, connection, metadata)
        licenses = SqliteLicenseRepository(registry, connection, metadata)
        await connection.run_sync(metadata.create_all)
        by_type: dict[Any, Any] = {
            UserRepository: users,
            LicenseRepository: licenses,
        }
        by_entity: dict[Any, Any] = {
            LicenseDomain: domains,
            License: licenses,
            User: users,
        }
        uow = cast(
            DomainUnitOfWork,
            SimpleNamespace(
                get=lambda repo_type: by_type[repo_type],
                get_for=lambda entity_type: by_entity[entity_type],
            ),
        )
        yield _World(uow, users, domains, licenses)
    await engine.dispose()


def _run(
    hosting: Hosting,
    scenario: Callable[[_World, ResolveAccessService], Awaitable[Access]],
) -> Access:
    async def go() -> Access:
        async with _world() as world:
            return await scenario(world, ResolveAccessService(hosting))

    return asyncio.run(go())


def _access_of(
    hosting: Hosting,
    user_age_days: float,
    setup: Callable[[_World, User], Awaitable[None]] | None = None,
) -> Access:
    async def scenario(world: _World, service: ResolveAccessService) -> Access:
        user = await world.user(user_age_days)
        if setup is not None:
            await setup(world, user)
        return await service.do_it(world.uow, user, _NOW)

    return _run(hosting, scenario)


class TestInitialLicense:
    """Everybody starts with a license of 30 days, which is a trial."""

    @pytest.mark.parametrize(
        ("hosting", "holder_kind"),
        [
            (Hosting.HOSTED_GLOBAL, LicenseHolderKind.USER),
            (Hosting.SELF_HOSTED, LicenseHolderKind.INSTANCE),
            (Hosting.LOCAL, LicenseHolderKind.INSTANCE),
        ],
    )
    def test_it_is_a_trial_for_30_days(
        self, hosting: Hosting, holder_kind: LicenseHolderKind
    ) -> None:
        """It covers 30 days from the day it was given."""

        async def setup(world: _World, user: User) -> None:
            await world.initial(user, holder_kind, days_ago=2)

        access = _access_of(hosting, user_age_days=2, setup=setup)

        assert access.state == AccessState.TRIAL
        assert access.ends_at == _days(28)

    @pytest.mark.parametrize(
        ("hosting", "holder_kind"),
        [
            (Hosting.HOSTED_GLOBAL, LicenseHolderKind.USER),
            (Hosting.SELF_HOSTED, LicenseHolderKind.INSTANCE),
        ],
    )
    def test_after_30_days_it_is_read_only(
        self, hosting: Hosting, holder_kind: LicenseHolderKind
    ) -> None:
        """It has no grace: once over, there is no license in force."""

        async def setup(world: _World, user: User) -> None:
            await world.initial(user, holder_kind, days_ago=31)

        access = _access_of(hosting, user_age_days=31, setup=setup)

        assert access.state == AccessState.READ_ONLY
        assert access.is_read_only
        assert access.ends_at == _days(-1)

    def test_a_hosted_license_follows_each_user(self) -> None:
        """On hosted, a newcomer has their own 30 days, whoever came first."""

        async def scenario(world: _World, service: ResolveAccessService) -> Access:
            old = await world.user(400)
            await world.initial(old, LicenseHolderKind.USER, days_ago=400)
            newcomer = await world.user(1)
            await world.initial(newcomer, LicenseHolderKind.USER, days_ago=1)
            return await service.do_it(world.uow, newcomer, _NOW)

        assert _run(Hosting.HOSTED_GLOBAL, scenario).state == AccessState.TRIAL

    @pytest.mark.parametrize("hosting", _INSTANCES)
    def test_an_instance_has_one_license_for_all_its_users(
        self, hosting: Hosting
    ) -> None:
        """A newcomer joins the instance's license, which does not start over."""

        async def scenario(world: _World, service: ResolveAccessService) -> Access:
            first = await world.user(40)
            await world.initial(first, LicenseHolderKind.INSTANCE, days_ago=40)
            newcomer = await world.user(1)
            return await service.do_it(world.uow, newcomer, _NOW)

        assert _run(hosting, scenario).state == AccessState.READ_ONLY

    @pytest.mark.parametrize("hosting", _INSTANCES)
    def test_it_survives_the_account_it_sits_under_closing(
        self, hosting: Hosting
    ) -> None:
        """The instance's license is the instance's, not its first user's."""

        async def scenario(world: _World, service: ResolveAccessService) -> Access:
            first = await world.user(5, archived=True)
            await world.initial(first, LicenseHolderKind.INSTANCE, days_ago=5)
            other = await world.user(1)
            return await service.do_it(world.uow, other, _NOW)

        assert _run(hosting, scenario).state == AccessState.TRIAL

    def test_a_user_without_any_license_is_read_only(self) -> None:
        """A user the backfill missed has nothing in force."""
        access = _access_of(Hosting.HOSTED_GLOBAL, user_age_days=2)

        assert access.state == AccessState.READ_ONLY
        assert access.ends_at is None


class TestLicense:
    """A license in force."""

    @pytest.mark.parametrize("hosting", _INSTANCES)
    def test_an_instance_license_is_licensed_until_it_ends(
        self, hosting: Hosting
    ) -> None:
        """A current license says its seats and licensee, and when it ends."""

        async def setup(world: _World, user: User) -> None:
            await world.license(user, ends_days=100, seats=7)

        access = _access_of(hosting, user_age_days=300, setup=setup)

        assert access.state == AccessState.LICENSED
        assert access.ends_at == _days(100)
        assert access.seats == LicenseSeats(7)
        assert access.licensee_name == LicenseeName("The Smiths")

    def test_a_hosted_license_is_the_users_own(self) -> None:
        """On hosted, the user's newest active license counts."""

        async def setup(world: _World, user: User) -> None:
            await world.license(
                user, holder_kind=LicenseHolderKind.USER, ends_days=20, seats=1
            )

        access = _access_of(Hosting.HOSTED_GLOBAL, user_age_days=300, setup=setup)

        assert access.state == AccessState.LICENSED
        assert access.ends_at == _days(20)

    @pytest.mark.parametrize(
        ("hosting", "holder_kind"),
        [
            (Hosting.HOSTED_GLOBAL, LicenseHolderKind.USER),
            (Hosting.SELF_HOSTED, LicenseHolderKind.INSTANCE),
            (Hosting.LOCAL, LicenseHolderKind.INSTANCE),
        ],
    )
    def test_the_license_runs_into_grace_and_then_out(
        self, hosting: Hosting, holder_kind: LicenseHolderKind
    ) -> None:
        """Past its end a license is in grace, and then it is nothing."""

        async def in_grace(world: _World, user: User) -> None:
            await world.license(
                user, holder_kind=holder_kind, ends_days=-5, grace_days=15
            )

        async def past_grace(world: _World, user: User) -> None:
            await world.license(
                user, holder_kind=holder_kind, ends_days=-16, grace_days=15
            )

        grace = _access_of(hosting, user_age_days=300, setup=in_grace)
        assert grace.state == AccessState.GRACE
        assert grace.ends_at == _days(10)
        assert grace.seats == LicenseSeats(5)
        assert not grace.is_read_only

        over = _access_of(hosting, user_age_days=300, setup=past_grace)
        assert over.state == AccessState.READ_ONLY

    def test_a_paid_license_takes_over_from_the_initial_one(self) -> None:
        """A license installed later is the newest, and is the one in force."""

        async def setup(world: _World, user: User) -> None:
            await world.initial(user, LicenseHolderKind.USER, days_ago=3)
            await world.license(
                user,
                holder_kind=LicenseHolderKind.USER,
                seats=1,
                installed_days_ago=1,
                ends_days=364,
            )

        access = _access_of(Hosting.HOSTED_GLOBAL, user_age_days=3, setup=setup)

        assert access.state == AccessState.LICENSED
        assert access.ends_at == _days(364)

    @pytest.mark.parametrize(
        ("hosting", "holder_kind"),
        [
            (Hosting.HOSTED_GLOBAL, LicenseHolderKind.USER),
            (Hosting.SELF_HOSTED, LicenseHolderKind.INSTANCE),
        ],
    )
    def test_a_superseded_or_revoked_license_counts_for_nothing(
        self, hosting: Hosting, holder_kind: LicenseHolderKind
    ) -> None:
        """Only an active license is in force."""

        async def superseded(world: _World, user: User) -> None:
            await world.supersede(await world.license(user, holder_kind=holder_kind))

        async def revoked(world: _World, user: User) -> None:
            await world.revoke(await world.license(user, holder_kind=holder_kind))

        assert _access_of(hosting, 300, setup=superseded).state == AccessState.READ_ONLY
        assert _access_of(hosting, 300, setup=revoked).state == AccessState.READ_ONLY

    def test_the_newest_active_license_wins(self) -> None:
        """A renewal installed later takes over from the one before."""

        async def setup(world: _World, user: User) -> None:
            await world.license(user, ends_days=5, seats=2, installed_days_ago=300)
            await world.license(user, ends_days=360, seats=9, installed_days_ago=1)

        access = _access_of(Hosting.SELF_HOSTED, 400, setup=setup)

        assert access.ends_at == _days(360)
        assert access.seats == LicenseSeats(9)

    def test_a_renewal_that_has_not_started_changes_nothing(self) -> None:
        """Uploaded early, a renewal waits: the current license still counts."""

        async def setup(world: _World, user: User) -> None:
            await world.license(user, ends_days=5, seats=2, installed_days_ago=300)
            await world.license(
                user, starts_days=5, ends_days=370, seats=9, installed_days_ago=1
            )

        access = _access_of(Hosting.SELF_HOSTED, 400, setup=setup)

        assert access.state == AccessState.LICENSED
        assert access.ends_at == _days(5)
        assert access.seats == LicenseSeats(2)

    def test_a_renewal_takes_over_once_it_starts(self) -> None:
        """A license running out its grace gives way to one that is in force."""

        async def setup(world: _World, user: User) -> None:
            await world.license(
                user,
                starts_days=-370,
                ends_days=-5,
                grace_days=30,
                seats=2,
                installed_days_ago=300,
            )
            await world.license(
                user, starts_days=-5, ends_days=360, seats=9, installed_days_ago=1
            )

        access = _access_of(Hosting.SELF_HOSTED, 400, setup=setup)

        assert access.state == AccessState.LICENSED
        assert access.seats == LicenseSeats(9)

    def test_access_names_the_license_it_comes_from(self) -> None:
        """So that the license page can tell which of them is the current one."""

        async def go() -> tuple[Access, License]:
            async with _world() as world:
                user = await world.user(400)
                installed = await world.license(user, ends_days=100)
                access = await ResolveAccessService(Hosting.SELF_HOSTED).do_it(
                    world.uow, user, _NOW
                )
                return access, installed

        access, installed = asyncio.run(go())

        assert access.license_ref_id == installed.ref_id

    def test_read_only_says_when_the_last_license_ran_out(self) -> None:
        """With none in force, it is the grace end of the last one that ran."""

        async def setup(world: _World, user: User) -> None:
            await world.license(
                user, starts_days=-500, ends_days=-100, grace_days=30, seats=2
            )

        access = _access_of(Hosting.SELF_HOSTED, 600, setup=setup)

        assert access.state == AccessState.READ_ONLY
        assert access.ends_at == _days(-70)
        assert access.license_ref_id is not None

    def test_read_only_with_only_a_future_license_has_no_end_to_show(self) -> None:
        """Nothing has run out yet, so there is nothing to say about it."""

        async def setup(world: _World, user: User) -> None:
            await world.license(user, starts_days=3, ends_days=368)

        access = _access_of(Hosting.SELF_HOSTED, 300, setup=setup)

        assert access.state == AccessState.READ_ONLY
        assert access.ends_at is None
        assert access.license_ref_id is None

    def test_a_license_that_has_not_started_is_not_in_force(self) -> None:
        """Before its start date a license gives nothing."""

        async def setup(world: _World, user: User) -> None:
            await world.license(user, starts_days=3, ends_days=368)

        assert (
            _access_of(Hosting.SELF_HOSTED, 300, setup=setup).state
            == AccessState.READ_ONLY
        )

    def test_a_hosted_license_belongs_to_one_user(self) -> None:
        """Someone else's license does not license you on hosted."""

        async def scenario(world: _World, service: ResolveAccessService) -> Access:
            other = await world.user(300)
            await world.license(other, holder_kind=LicenseHolderKind.USER)
            me = await world.user(300)
            return await service.do_it(world.uow, me, _NOW)

        assert _run(Hosting.HOSTED_GLOBAL, scenario).state == AccessState.READ_ONLY

    @pytest.mark.parametrize("hosting", _INSTANCES)
    def test_an_instance_license_covers_every_user(self, hosting: Hosting) -> None:
        """Whoever uploaded it, it applies to everybody on the instance."""

        async def scenario(world: _World, service: ResolveAccessService) -> Access:
            admin = await world.user(300)
            await world.license(admin)
            someone_else = await world.user(5)
            return await service.do_it(world.uow, someone_else, _NOW)

        assert _run(hosting, scenario).state == AccessState.LICENSED

    def test_a_hosted_license_does_not_license_an_instance(self) -> None:
        """An instance looks for an instance license, not for a user one."""

        async def setup(world: _World, user: User) -> None:
            await world.license(user, holder_kind=LicenseHolderKind.USER)

        assert (
            _access_of(Hosting.SELF_HOSTED, 300, setup=setup).state
            == AccessState.READ_ONLY
        )

    def test_an_instance_license_does_not_license_hosted(self) -> None:
        """Hosted looks for the user's own license, not an instance one."""

        async def setup(world: _World, user: User) -> None:
            await world.license(user, holder_kind=LicenseHolderKind.INSTANCE)

        assert (
            _access_of(Hosting.HOSTED_GLOBAL, 300, setup=setup).state
            == AccessState.READ_ONLY
        )


class TestAppStoreReview:
    """Accounts made for app store review are never read-only."""

    @pytest.mark.parametrize("hosting", list(Hosting))
    def test_always_licensed(self, hosting: Hosting) -> None:
        """Even long after anything would have ended."""

        async def scenario(world: _World, service: ResolveAccessService) -> Access:
            reviewer = await world.user(900, app_store_review=True)
            return await service.do_it(world.uow, reviewer, _NOW)

        access = _run(hosting, scenario)

        assert access.state == AccessState.LICENSED
        assert access.ends_at is None
