"""Tests for working out where a user stands with their license.

They run against real repositories over an in-memory SQLite database, so that
the queries that find the license in force are the ones that ship.
"""

import asyncio
from collections.abc import Awaitable, Callable

import pytest
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.access import Access
from jupiter.core.licensing.access_state import AccessState
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.license import License
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.service.resolve_access import ResolveAccessService
from jupiter.core.licensing.testing.sqlite_world import (
    NOW,
    LicensingWorld,
    context_at,
    days,
    licensing_world,
)
from jupiter.core.users.root import User

_INSTANCES = [Hosting.SELF_HOSTED, Hosting.LOCAL]


def _run(
    hosting: Hosting,
    scenario: Callable[[LicensingWorld, ResolveAccessService], Awaitable[Access]],
) -> Access:
    async def go() -> Access:
        async with licensing_world() as world:
            return await scenario(world, ResolveAccessService(hosting))

    return asyncio.run(go())


def _access_of(
    hosting: Hosting,
    user_age_days: float,
    setup: Callable[[LicensingWorld, User], Awaitable[None]] | None = None,
) -> Access:
    async def scenario(world: LicensingWorld, service: ResolveAccessService) -> Access:
        user = await world.user(user_age_days)
        if setup is not None:
            await setup(world, user)
        return await service.do_it(world.uow, user, NOW)

    return _run(hosting, scenario)


# Everybody starts with a license of 30 days, which is a trial.
@pytest.mark.parametrize(
    ("hosting", "holder_kind"),
    [
        (Hosting.HOSTED_GLOBAL, LicenseHolderKind.USER),
        (Hosting.SELF_HOSTED, LicenseHolderKind.INSTANCE),
        (Hosting.LOCAL, LicenseHolderKind.INSTANCE),
    ],
)
def test_it_is_a_trial_for_30_days(
    hosting: Hosting, holder_kind: LicenseHolderKind
) -> None:
    """It covers 30 days from the day it was given."""

    async def setup(world: LicensingWorld, user: User) -> None:
        await world.initial(user, holder_kind, days_ago=2)

    access = _access_of(hosting, user_age_days=2, setup=setup)

    assert access.state == AccessState.TRIAL
    assert access.ends_at == days(28)


@pytest.mark.parametrize(
    ("hosting", "holder_kind"),
    [
        (Hosting.HOSTED_GLOBAL, LicenseHolderKind.USER),
        (Hosting.SELF_HOSTED, LicenseHolderKind.INSTANCE),
    ],
)
def test_after_30_days_it_is_read_only(
    hosting: Hosting, holder_kind: LicenseHolderKind
) -> None:
    """It has no grace: once over, there is no license in force."""

    async def setup(world: LicensingWorld, user: User) -> None:
        await world.initial(user, holder_kind, days_ago=31)

    access = _access_of(hosting, user_age_days=31, setup=setup)

    assert access.state == AccessState.READ_ONLY
    assert access.is_read_only
    assert access.ends_at == days(-1)


def test_a_hosted_license_follows_each_user() -> None:
    """On hosted, a newcomer has their own 30 days, whoever came first."""

    async def scenario(world: LicensingWorld, service: ResolveAccessService) -> Access:
        old = await world.user(400)
        await world.initial(old, LicenseHolderKind.USER, days_ago=400)
        newcomer = await world.user(1)
        await world.initial(newcomer, LicenseHolderKind.USER, days_ago=1)
        return await service.do_it(world.uow, newcomer, NOW)

    assert _run(Hosting.HOSTED_GLOBAL, scenario).state == AccessState.TRIAL


@pytest.mark.parametrize("hosting", _INSTANCES)
def test_an_instance_has_one_license_for_all_its_users(hosting: Hosting) -> None:
    """A newcomer joins the instance's license, which does not start over."""

    async def scenario(world: LicensingWorld, service: ResolveAccessService) -> Access:
        first = await world.user(40)
        await world.initial(first, LicenseHolderKind.INSTANCE, days_ago=40)
        newcomer = await world.user(1)
        return await service.do_it(world.uow, newcomer, NOW)

    assert _run(hosting, scenario).state == AccessState.READ_ONLY


@pytest.mark.parametrize("hosting", _INSTANCES)
def test_it_survives_the_account_it_sits_under_closing(hosting: Hosting) -> None:
    """The instance's license is the instance's, not its first user's."""

    async def scenario(world: LicensingWorld, service: ResolveAccessService) -> Access:
        first = await world.user(5, archived=True)
        await world.initial(first, LicenseHolderKind.INSTANCE, days_ago=5)
        other = await world.user(1)
        return await service.do_it(world.uow, other, NOW)

    assert _run(hosting, scenario).state == AccessState.TRIAL


def test_a_user_without_any_license_is_read_only() -> None:
    """A user the backfill missed has nothing in force."""
    access = _access_of(Hosting.HOSTED_GLOBAL, user_age_days=2)

    assert access.state == AccessState.READ_ONLY
    assert access.ends_at is None


def test_a_hosted_user_without_a_license_domain_is_read_only() -> None:
    """It is not meant to happen, but it must not break every page."""

    async def setup(world: LicensingWorld, user: User) -> None:
        domain = await world.domains.load_by_parent(user.ref_id)
        await world.domains.remove(context_at(NOW), domain.ref_id)

    access = _access_of(Hosting.HOSTED_GLOBAL, user_age_days=2, setup=setup)

    assert access.state == AccessState.READ_ONLY


# A license in force.
@pytest.mark.parametrize("hosting", _INSTANCES)
def test_an_instance_license_is_licensed_until_it_ends(hosting: Hosting) -> None:
    """A current license says its seats and licensee, and when it ends."""

    async def setup(world: LicensingWorld, user: User) -> None:
        await world.license(user, ends_days=100, seats=7)

    access = _access_of(hosting, user_age_days=300, setup=setup)

    assert access.state == AccessState.LICENSED
    assert access.ends_at == days(100)
    assert access.seats == LicenseSeats(7)
    assert access.licensee_name == LicenseeName("The Smiths")


def test_a_hosted_license_is_the_users_own() -> None:
    """On hosted, the user's newest active license counts."""

    async def setup(world: LicensingWorld, user: User) -> None:
        await world.license(
            user, holder_kind=LicenseHolderKind.USER, ends_days=20, seats=1
        )

    access = _access_of(Hosting.HOSTED_GLOBAL, user_age_days=300, setup=setup)

    assert access.state == AccessState.LICENSED
    assert access.ends_at == days(20)


@pytest.mark.parametrize(
    ("hosting", "holder_kind"),
    [
        (Hosting.HOSTED_GLOBAL, LicenseHolderKind.USER),
        (Hosting.SELF_HOSTED, LicenseHolderKind.INSTANCE),
        (Hosting.LOCAL, LicenseHolderKind.INSTANCE),
    ],
)
def test_the_license_runs_into_grace_and_then_out(
    hosting: Hosting, holder_kind: LicenseHolderKind
) -> None:
    """Past its end a license is in grace, and then it is nothing."""

    async def in_grace(world: LicensingWorld, user: User) -> None:
        await world.license(user, holder_kind=holder_kind, ends_days=-5, grace_days=15)

    async def past_grace(world: LicensingWorld, user: User) -> None:
        await world.license(user, holder_kind=holder_kind, ends_days=-16, grace_days=15)

    grace = _access_of(hosting, user_age_days=300, setup=in_grace)
    assert grace.state == AccessState.GRACE
    assert grace.ends_at == days(10)
    assert grace.seats == LicenseSeats(5)
    assert not grace.is_read_only

    over = _access_of(hosting, user_age_days=300, setup=past_grace)
    assert over.state == AccessState.READ_ONLY


def test_a_paid_license_takes_over_from_the_initial_one() -> None:
    """A license installed later is the newest, and is the one in force."""

    async def setup(world: LicensingWorld, user: User) -> None:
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
    assert access.ends_at == days(364)


@pytest.mark.parametrize(
    ("hosting", "holder_kind"),
    [
        (Hosting.HOSTED_GLOBAL, LicenseHolderKind.USER),
        (Hosting.SELF_HOSTED, LicenseHolderKind.INSTANCE),
    ],
)
def test_a_superseded_or_revoked_license_counts_for_nothing(
    hosting: Hosting, holder_kind: LicenseHolderKind
) -> None:
    """Only an active license is in force."""

    async def superseded(world: LicensingWorld, user: User) -> None:
        await world.supersede(await world.license(user, holder_kind=holder_kind))

    async def revoked(world: LicensingWorld, user: User) -> None:
        await world.revoke(await world.license(user, holder_kind=holder_kind))

    assert _access_of(hosting, 300, setup=superseded).state == AccessState.READ_ONLY
    assert _access_of(hosting, 300, setup=revoked).state == AccessState.READ_ONLY


def test_the_newest_active_license_wins() -> None:
    """A renewal installed later takes over from the one before."""

    async def setup(world: LicensingWorld, user: User) -> None:
        await world.license(user, ends_days=5, seats=2, installed_days_ago=300)
        await world.license(user, ends_days=360, seats=9, installed_days_ago=1)

    access = _access_of(Hosting.SELF_HOSTED, 400, setup=setup)

    assert access.ends_at == days(360)
    assert access.seats == LicenseSeats(9)


def test_a_renewal_that_has_not_started_changes_nothing() -> None:
    """Uploaded early, a renewal waits: the current license still counts."""

    async def setup(world: LicensingWorld, user: User) -> None:
        await world.license(user, ends_days=5, seats=2, installed_days_ago=300)
        await world.license(
            user, starts_days=5, ends_days=370, seats=9, installed_days_ago=1
        )

    access = _access_of(Hosting.SELF_HOSTED, 400, setup=setup)

    assert access.state == AccessState.LICENSED
    assert access.ends_at == days(5)
    assert access.seats == LicenseSeats(2)


def test_a_renewal_takes_over_once_it_starts() -> None:
    """A license running out its grace gives way to one that is in force."""

    async def setup(world: LicensingWorld, user: User) -> None:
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


def test_access_names_the_license_it_comes_from() -> None:
    """So that the license page can tell which of them is the current one."""

    async def go() -> tuple[Access, License]:
        async with licensing_world() as world:
            user = await world.user(400)
            installed = await world.license(user, ends_days=100)
            access = await ResolveAccessService(Hosting.SELF_HOSTED).do_it(
                world.uow, user, NOW
            )
            return access, installed

    access, installed = asyncio.run(go())

    assert access.license_ref_id == installed.ref_id


def test_read_only_says_when_the_last_license_ran_out() -> None:
    """With none in force, it is the grace end of the last one that ran."""

    async def setup(world: LicensingWorld, user: User) -> None:
        await world.license(
            user, starts_days=-500, ends_days=-100, grace_days=30, seats=2
        )

    access = _access_of(Hosting.SELF_HOSTED, 600, setup=setup)

    assert access.state == AccessState.READ_ONLY
    assert access.ends_at == days(-70)
    assert access.license_ref_id is not None


def test_read_only_with_only_a_future_license_has_no_end_to_show() -> None:
    """Nothing has run out yet, so there is nothing to say about it."""

    async def setup(world: LicensingWorld, user: User) -> None:
        await world.license(user, starts_days=3, ends_days=368)

    access = _access_of(Hosting.SELF_HOSTED, 300, setup=setup)

    assert access.state == AccessState.READ_ONLY
    assert access.ends_at is None
    assert access.license_ref_id is None


def test_a_license_that_has_not_started_is_not_in_force() -> None:
    """Before its start date a license gives nothing."""

    async def setup(world: LicensingWorld, user: User) -> None:
        await world.license(user, starts_days=3, ends_days=368)

    assert (
        _access_of(Hosting.SELF_HOSTED, 300, setup=setup).state == AccessState.READ_ONLY
    )


def test_a_hosted_license_belongs_to_one_user() -> None:
    """Someone else's license does not license you on hosted."""

    async def scenario(world: LicensingWorld, service: ResolveAccessService) -> Access:
        other = await world.user(300)
        await world.license(other, holder_kind=LicenseHolderKind.USER)
        me = await world.user(300)
        return await service.do_it(world.uow, me, NOW)

    assert _run(Hosting.HOSTED_GLOBAL, scenario).state == AccessState.READ_ONLY


@pytest.mark.parametrize("hosting", _INSTANCES)
def test_an_instance_license_covers_every_user(hosting: Hosting) -> None:
    """Whoever uploaded it, it applies to everybody on the instance."""

    async def scenario(world: LicensingWorld, service: ResolveAccessService) -> Access:
        admin = await world.user(300)
        await world.license(admin)
        someone_else = await world.user(5)
        return await service.do_it(world.uow, someone_else, NOW)

    assert _run(hosting, scenario).state == AccessState.LICENSED


def test_a_hosted_license_does_not_license_an_instance() -> None:
    """An instance looks for an instance license, not for a user one."""

    async def setup(world: LicensingWorld, user: User) -> None:
        await world.license(user, holder_kind=LicenseHolderKind.USER)

    assert (
        _access_of(Hosting.SELF_HOSTED, 300, setup=setup).state == AccessState.READ_ONLY
    )


def test_an_instance_license_does_not_license_hosted() -> None:
    """Hosted looks for the user's own license, not an instance one."""

    async def setup(world: LicensingWorld, user: User) -> None:
        await world.license(user, holder_kind=LicenseHolderKind.INSTANCE)

    assert (
        _access_of(Hosting.HOSTED_GLOBAL, 300, setup=setup).state
        == AccessState.READ_ONLY
    )


# Accounts made for app store review are never read-only.
@pytest.mark.parametrize("hosting", list(Hosting))
def test_always_licensed(hosting: Hosting) -> None:
    """Even long after anything would have ended."""

    async def scenario(world: LicensingWorld, service: ResolveAccessService) -> Access:
        reviewer = await world.user(900, app_store_review=True)
        return await service.do_it(world.uow, reviewer, NOW)

    access = _run(hosting, scenario)

    assert access.state == AccessState.LICENSED
    assert access.ends_at is None
