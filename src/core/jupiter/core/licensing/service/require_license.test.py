"""Tests for needing a license in force to add and change things."""

from typing import Any

import pytest
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.access import Access
from jupiter.core.licensing.access_state import AccessState
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.license_required_error import LicenseRequiredError
from jupiter.core.licensing.service.require_license import RequireLicenseService
from jupiter.core.licensing.testing.sqlite_world import (
    NOW,
    LicensingWorld,
    run_in_licensing_world,
)
from jupiter.core.users.root import User


async def _trial(
    world_: LicensingWorld, owner: User, holder_kind: LicenseHolderKind
) -> None:
    await world_.initial(owner, holder_kind, days_ago=5)


async def _gate(
    world_: LicensingWorld, owner: User, hosting: Hosting = Hosting.SELF_HOSTED
) -> Access:
    return await RequireLicenseService(hosting).do_it(world_.uow, owner, NOW)


# Adding and changing things needs a license in force, whatever its kind.
def test_a_trial_a_license_and_a_grace_period_all_allow_it() -> None:
    """Only read-only, with nothing in force, refuses."""

    async def scenario(world_: LicensingWorld) -> list[AccessState]:
        admin = await world_.user(5)
        states = []
        await _trial(world_, admin, LicenseHolderKind.INSTANCE)
        states.append((await _gate(world_, admin)).state)
        paid = await world_.license(admin, starts_days=-1, ends_days=300)
        states.append((await _gate(world_, admin)).state)
        await world_.supersede(paid)
        await world_.license(admin, starts_days=-100, ends_days=-5, grace_days=30)
        # The trial is still in force and outranks the grace period.
        states.append((await _gate(world_, admin)).state)
        return states

    assert run_in_licensing_world(scenario) == [
        AccessState.TRIAL,
        AccessState.LICENSED,
        AccessState.TRIAL,
    ]


def test_a_license_in_its_grace_period_still_allows_it() -> None:
    """The grace period is for catching up, not for being locked out."""

    async def scenario(world_: LicensingWorld) -> Any:
        admin = await world_.user(60)
        await world_.license(admin, starts_days=-100, ends_days=-5, grace_days=30)
        return await _gate(world_, admin)

    assert run_in_licensing_world(scenario).state == AccessState.GRACE


def test_with_nothing_in_force_it_is_refused_and_says_what_to_do() -> None:
    """The refusal names the way out, and what is still open."""

    async def scenario(world_: LicensingWorld) -> None:
        admin = await world_.user(60)
        await world_.license(admin, starts_days=-100, ends_days=-40, grace_days=30)
        await _gate(world_, admin)

    with pytest.raises(LicenseRequiredError, match="upload a new license"):
        run_in_licensing_world(scenario)


def test_on_hosted_it_is_the_users_own_license_that_counts() -> None:
    """Someone else's license on the same deployment changes nothing."""

    async def scenario(world_: LicensingWorld) -> str:
        other = await world_.user(60)
        await world_.license(other, holder_kind=LicenseHolderKind.USER)
        mine = await world_.user(60)
        await world_.license(
            mine,
            holder_kind=LicenseHolderKind.USER,
            starts_days=-100,
            ends_days=-40,
            grace_days=15,
        )
        try:
            await _gate(world_, mine, Hosting.HOSTED_GLOBAL)
        except LicenseRequiredError as err:
            return str(err)
        return ""

    assert "Get a new license" in run_in_licensing_world(scenario)
