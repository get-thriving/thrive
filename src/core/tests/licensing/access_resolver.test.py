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
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.impl.sqlite_repository import (
    SqliteLicenseDomainRepository,
    SqliteLicenseRepository,
)
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.licensing.license_channel import LicenseChannel
from jupiter.core.licensing.license_grace_days import LicenseGraceDays
from jupiter.core.licensing.license_holder_kind import LicenseHolderKind
from jupiter.core.licensing.license_jti import LicenseJti
from jupiter.core.licensing.license_kid import LicenseKid
from jupiter.core.licensing.license_seats import LicenseSeats
from jupiter.core.licensing.license_source import LicenseSource
from jupiter.core.licensing.license_token_text import LicenseTokenText
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.resolver import AccessResolver
from jupiter.core.users.impl.sqlite_repository import SqliteUserRepository
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User, UserRepository
from jupiter.framework.base.adate import ADate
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
_INSTANCES = [Hosting.SELF_HOSTED, Hosting.LOCAL]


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
        by_entity: dict[Any, Any] = {LicenseDomain: domains}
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
    scenario: Callable[[_World, AccessResolver], Awaitable[Access]],
    enforced_from: ADate | None = None,
) -> Access:
    async def go() -> Access:
        async with _world() as world:
            return await scenario(world, AccessResolver(hosting, enforced_from))

    return asyncio.run(go())


def _access_of(
    hosting: Hosting,
    user_age_days: float,
    enforced_from: ADate | None = None,
    setup: Callable[[_World, User], Awaitable[None]] | None = None,
) -> Access:
    async def scenario(world: _World, resolver: AccessResolver) -> Access:
        user = await world.user(user_age_days)
        if setup is not None:
            await setup(world, user)
        return await resolver.resolve(world.uow, user, _NOW)

    return _run(hosting, scenario, enforced_from)


class TestTrial:
    """No license: a trial, and then read-only."""

    @pytest.mark.parametrize("hosting", list(Hosting))
    def test_a_new_user_is_on_trial_for_30_days(self, hosting: Hosting) -> None:
        """The trial runs 30 days from sign-up."""
        access = _access_of(hosting, user_age_days=2)

        assert access.state == AccessState.TRIAL
        assert access.ends_at == _days(28)
        assert access.seats is None
        assert not access.blocks_changes

    @pytest.mark.parametrize("hosting", list(Hosting))
    def test_after_the_trial_it_is_read_only(self, hosting: Hosting) -> None:
        """Once the trial ended, with no license, the state is read-only."""
        access = _access_of(hosting, user_age_days=31)

        assert access.state == AccessState.READ_ONLY
        assert access.is_read_only
        assert access.ends_at == _days(-1)

    def test_a_hosted_trial_follows_each_user(self) -> None:
        """On hosted, a newcomer has their own trial, whoever came first."""

        async def scenario(world: _World, resolver: AccessResolver) -> Access:
            await world.user(400)
            newcomer = await world.user(1)
            return await resolver.resolve(world.uow, newcomer, _NOW)

        assert _run(Hosting.HOSTED_GLOBAL, scenario).state == AccessState.TRIAL

    @pytest.mark.parametrize("hosting", _INSTANCES)
    def test_an_instance_trial_starts_with_its_first_user(
        self, hosting: Hosting
    ) -> None:
        """On an instance, a newcomer joins a trial that is already running."""

        async def scenario(world: _World, resolver: AccessResolver) -> Access:
            await world.user(40)
            newcomer = await world.user(1)
            return await resolver.resolve(world.uow, newcomer, _NOW)

        access = _run(hosting, scenario)

        assert access.state == AccessState.READ_ONLY
        assert access.ends_at == _days(-10)

    @pytest.mark.parametrize("hosting", _INSTANCES)
    def test_archived_users_still_start_the_instance_trial(
        self, hosting: Hosting
    ) -> None:
        """Closing the first user's account does not restart the trial."""

        async def scenario(world: _World, resolver: AccessResolver) -> Access:
            await world.user(40, archived=True)
            admin = await world.user(1)
            return await resolver.resolve(world.uow, admin, _NOW)

        assert _run(hosting, scenario).state == AccessState.READ_ONLY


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
        assert not grace.blocks_changes

        over = _access_of(hosting, user_age_days=300, setup=past_grace)
        assert over.state == AccessState.READ_ONLY

    def test_an_expired_license_falls_back_to_a_trial_still_running(self) -> None:
        """A short comp for someone new does not end their trial early."""

        async def setup(world: _World, user: User) -> None:
            await world.license(
                user,
                holder_kind=LicenseHolderKind.USER,
                starts_days=-6,
                ends_days=-3,
                grace_days=0,
            )

        access = _access_of(Hosting.HOSTED_GLOBAL, user_age_days=7, setup=setup)

        assert access.state == AccessState.TRIAL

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

        async def scenario(world: _World, resolver: AccessResolver) -> Access:
            other = await world.user(300)
            await world.license(other, holder_kind=LicenseHolderKind.USER)
            me = await world.user(300)
            return await resolver.resolve(world.uow, me, _NOW)

        assert _run(Hosting.HOSTED_GLOBAL, scenario).state == AccessState.READ_ONLY

    @pytest.mark.parametrize("hosting", _INSTANCES)
    def test_an_instance_license_covers_every_user(self, hosting: Hosting) -> None:
        """Whoever uploaded it, it applies to everybody on the instance."""

        async def scenario(world: _World, resolver: AccessResolver) -> Access:
            admin = await world.user(300)
            await world.license(admin)
            someone_else = await world.user(5)
            return await resolver.resolve(world.uow, someone_else, _NOW)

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
        """Even long after the trial, with enforcement on."""

        async def scenario(world: _World, resolver: AccessResolver) -> Access:
            reviewer = await world.user(900, app_store_review=True)
            return await resolver.resolve(world.uow, reviewer, _NOW)

        access = _run(hosting, scenario, ADate.from_components(2020, 1, 1))

        assert access.state == AccessState.LICENSED
        assert access.ends_at is None
        assert not access.blocks_changes


class TestEnforcement:
    """The result says whether licensing is being enforced."""

    def test_it_is_off_without_a_date(self) -> None:
        """Read-only is only a state until there is a date to enforce from."""
        access = _access_of(Hosting.HOSTED_GLOBAL, user_age_days=900)

        assert access.state == AccessState.READ_ONLY
        assert not access.enforced
        assert not access.blocks_changes

    def test_it_is_off_before_the_date(self) -> None:
        """A date in the future enforces nothing yet."""
        in_ten_days = ADate.from_timestamp(_days(10))

        assert not _access_of(Hosting.HOSTED_GLOBAL, 900, in_ten_days).enforced

    def test_it_is_on_from_the_date(self) -> None:
        """From the day on, read-only blocks changes."""
        today = ADate.from_timestamp(_NOW)
        access = _access_of(Hosting.HOSTED_GLOBAL, 900, today)

        assert access.enforced
        # They were older than the switch, so they get 30 days from it.
        assert access.state == AccessState.TRIAL
        assert not access.blocks_changes

    def test_a_user_older_than_the_date_has_30_days_from_it(self) -> None:
        """Existing users are not locked out the moment licensing is switched on."""
        switched_on = ADate.from_timestamp(_days(-29))

        in_trial = _access_of(Hosting.HOSTED_GLOBAL, 500, switched_on)
        assert in_trial.state == AccessState.TRIAL
        assert (
            in_trial.ends_at
            == switched_on.to_timestamp_at_start_of_day().add_minutes(30 * 24 * 60)
        )

        switched_on = ADate.from_timestamp(_days(-31))
        over = _access_of(Hosting.HOSTED_GLOBAL, 500, switched_on)
        assert over.state == AccessState.READ_ONLY
        assert over.enforced
        assert over.blocks_changes

    def test_a_user_newer_than_the_date_has_30_days_from_signing_up(self) -> None:
        """Someone who signed up after the switch has their own 30 days."""
        switched_on = ADate.from_timestamp(_days(-200))

        access = _access_of(Hosting.HOSTED_GLOBAL, 10, switched_on)

        assert access.state == AccessState.TRIAL
        assert access.ends_at == _days(20)
