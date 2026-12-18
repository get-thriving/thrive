"""Tests for an admin seeing where the instance stands with its license."""

from typing import Any

from jupiter.core.admin.use_case.load_license_info import (
    AdminLoadLicenseInfoArgs,
    AdminLoadLicenseInfoUseCase,
)
from jupiter.core.licensing.access_state import AccessState
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.status import LicenseStatus
from jupiter.core.licensing.testing.sqlite_world import (
    LicensingWorld,
    licensing_use_case,
    run_in_licensing_world,
)
from jupiter.core.testing.logged_in_context import make_readonly_context


# An admin sees where the instance stands.
def test_it_shows_the_license_the_history_and_the_seats_used() -> None:
    """The current one, all of them newest first, and users plus invites."""

    async def scenario(world_: LicensingWorld) -> Any:
        admin = await world_.user(40)
        await world_.user(30)
        old = await world_.license(
            admin,
            starts_days=-40,
            ends_days=-5,
            grace_days=0,
            installed_days_ago=40,
        )
        await world_.supersede(old)
        current = await world_.license(
            admin, starts_days=-5, ends_days=360, installed_days_ago=5, seats=9
        )
        await world_.invite(admin, "bob@example.com")
        await world_.invite(admin, "cat@example.com")
        result = await licensing_use_case(
            AdminLoadLicenseInfoUseCase
        )._perform_transactional_read(
            world_.uow, make_readonly_context(admin), AdminLoadLicenseInfoArgs()
        )
        return result, current, old

    result, current, old = run_in_licensing_world(scenario)

    assert result.access.state == AccessState.LICENSED
    assert result.access.seats == LicenseSeats(9)
    assert result.current is not None
    assert result.current.ref_id == current.ref_id
    assert [summary.ref_id for summary in result.licenses] == [
        current.ref_id,
        old.ref_id,
    ]
    assert result.licenses[1].status == LicenseStatus.SUPERSEDED
    assert result.seats_used == 4


def test_with_no_license_in_force_there_is_no_current_one() -> None:
    """An instance whose licenses ran out is read-only, and has none current."""

    async def scenario(world_: LicensingWorld) -> Any:
        admin = await world_.user(400)
        await world_.license(
            admin,
            starts_days=-390,
            ends_days=-40,
            grace_days=0,
            installed_days_ago=390,
        )
        return await licensing_use_case(
            AdminLoadLicenseInfoUseCase
        )._perform_transactional_read(
            world_.uow, make_readonly_context(admin), AdminLoadLicenseInfoArgs()
        )

    result = run_in_licensing_world(scenario)

    assert result.access.state == AccessState.READ_ONLY
    assert len(result.licenses) == 1
    assert result.seats_used == 1
