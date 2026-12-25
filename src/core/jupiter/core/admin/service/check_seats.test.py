"""Tests for an instance letting in no more users than its license has seats."""

import pytest
from jupiter.core.admin.service.check_seats import CheckSeatsService
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.license_required_error import LicenseRequiredError
from jupiter.core.licensing.testing.sqlite_world import (
    NOW,
    LicensingWorld,
    run_in_licensing_world,
)
from jupiter.framework.errors import InputValidationError


# An instance lets in no more users than its license has seats.
def test_an_invite_is_allowed_while_there_is_a_seat_left() -> None:
    """Users and pending invites take seats; archived users do not."""

    async def scenario(world_: LicensingWorld) -> None:
        admin = await world_.user(30)
        await world_.license(admin, seats=3)
        await world_.user(20, archived=True)
        await world_.invite(admin, "one@example.com")
        await CheckSeatsService(Hosting.SELF_HOSTED).check_can_invite(world_.uow, NOW)

    run_in_licensing_world(scenario)


def test_an_invite_is_refused_when_the_seats_are_taken() -> None:
    """The admin, a user and a pending invite fill three seats."""

    async def scenario(world_: LicensingWorld) -> None:
        admin = await world_.user(30)
        await world_.license(admin, seats=3)
        await world_.user(20)
        await world_.invite(admin, "one@example.com")
        await CheckSeatsService(Hosting.SELF_HOSTED).check_can_invite(world_.uow, NOW)

    with pytest.raises(InputValidationError, match="All 3 seats"):
        run_in_licensing_world(scenario)


def test_the_invite_that_is_being_used_holds_its_seat() -> None:
    """Signing up from an invite takes over the seat it held."""

    async def scenario(world_: LicensingWorld) -> None:
        admin = await world_.user(30)
        await world_.license(admin, seats=2)
        await world_.invite(admin, "one@example.com")
        await CheckSeatsService(Hosting.SELF_HOSTED).check_can_sign_up_from_invite(
            world_.uow, NOW
        )

    run_in_licensing_world(scenario)


def test_signing_up_is_refused_when_the_license_shrank() -> None:
    """An invite made under a bigger license can be left without a seat."""

    async def scenario(world_: LicensingWorld) -> None:
        admin = await world_.user(30)
        await world_.user(20)
        await world_.invite(admin, "one@example.com")
        await world_.license(admin, seats=2)
        await CheckSeatsService(Hosting.SELF_HOSTED).check_can_sign_up_from_invite(
            world_.uow, NOW
        )

    with pytest.raises(InputValidationError, match="All 2 seats"):
        run_in_licensing_world(scenario)


def test_with_no_license_in_force_there_are_no_seats_to_give() -> None:
    """A read-only instance does not let anyone else in."""

    async def scenario(world_: LicensingWorld) -> None:
        admin = await world_.user(60)
        await world_.license(admin, starts_days=-100, ends_days=-40, grace_days=30)
        await CheckSeatsService(Hosting.SELF_HOSTED).check_can_invite(world_.uow, NOW)

    with pytest.raises(LicenseRequiredError, match="no seats"):
        run_in_licensing_world(scenario)
