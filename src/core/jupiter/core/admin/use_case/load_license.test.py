"""Tests for an admin opening one license of the instance."""

from typing import Any

import pytest
from jupiter.core.admin.use_case.load_license import (
    AdminLoadLicenseArgs,
    AdminLoadLicenseUseCase,
)
from jupiter.core.licensing.access_state import AccessState
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.licensing.status import LicenseStatus
from jupiter.core.licensing.testing.sqlite_world import (
    LicensingWorld,
    licensing_use_case,
    run_in_licensing_world,
)
from jupiter.core.testing.logged_in_context import make_readonly_context
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


def _load(ref_id: Any, scenario_setup: Any) -> Any:
    async def scenario(world_: LicensingWorld) -> Any:
        admin = await world_.user(40)
        known = await scenario_setup(world_, admin)
        return await licensing_use_case(
            AdminLoadLicenseUseCase
        )._perform_transactional_read(
            world_.uow,
            make_readonly_context(admin),
            AdminLoadLicenseArgs(ref_id=known if ref_id is None else ref_id),
        )

    return run_in_licensing_world(scenario)


# An admin opens one license of the instance.
def test_it_shows_the_license_as_of_now() -> None:
    """What is stored, where it stands, and where it came from."""

    async def setup(world_: LicensingWorld, admin: User) -> Any:
        return (await world_.license(admin, seats=9)).ref_id

    result = _load(None, setup)

    assert result.license.seats == LicenseSeats(9)
    assert result.license.status == LicenseStatus.ACTIVE
    assert result.license.state == AccessState.LICENSED
    assert result.license.source == LicenseSource.MANUAL


def test_a_replaced_license_can_still_be_opened() -> None:
    """History is the point: it says it was replaced, and is not in force."""

    async def setup(world_: LicensingWorld, admin: User) -> Any:
        old = await world_.license(admin)
        return (await world_.supersede(old)).ref_id

    result = _load(None, setup)

    assert result.license.status == LicenseStatus.SUPERSEDED
    assert result.license.state is None


def test_a_license_of_a_user_is_not_the_instances_to_show() -> None:
    """The one each user starts with is found like one that never was."""

    async def setup(world_: LicensingWorld, admin: User) -> Any:
        return (await world_.initial(admin, LicenseHolderKind.USER, days_ago=1)).ref_id

    with pytest.raises(EntityNotFoundError):
        _load(None, setup)


def test_a_license_that_is_not_there_is_not_found() -> None:
    """An id nobody has."""

    async def setup(world_: LicensingWorld, admin: User) -> Any:
        return None

    with pytest.raises(EntityNotFoundError):
        _load(EntityId("9999"), setup)
