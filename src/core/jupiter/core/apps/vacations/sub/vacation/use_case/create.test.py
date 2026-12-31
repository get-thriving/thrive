"""Tests for creating a vacation."""

import pytest
from jupiter.core.apps.vacations.sub.vacation.root import Vacation
from jupiter.core.apps.vacations.testing.builders import a_vacation, vacation_link
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import status_of
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_vacation_is_made_with_its_block_of_days(world: World) -> None:
    """Owned by its maker, and taking up its days, the last one too."""
    created = await a_vacation(world, "Beach", "2026-07-01", "2026-07-10")

    async with world.uow() as uow:
        stored = await uow.get_for(Vacation).load_by_id(created.new_vacation.ref_id)
    block = created.new_time_event_block
    assert stored == created.new_vacation
    assert str(stored.name) == "Beach"
    assert block.owner == vacation_link(stored)
    assert block.start_date == ADate.from_str("2026-07-01")
    assert block.duration_days == 10
    status = await status_of(world, vacation_link(stored), world.user_ref_id)
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_a_vacation_ends_after_it_starts(world: World) -> None:
    """A day-long one is refused too, for now."""
    with pytest.raises(InputValidationError, match="start date after the end date"):
        await a_vacation(world, start_date="2026-07-01", end_date="2026-07-01")


async def test_vacations_need_the_feature(world: World) -> None:
    """Without it there are none to make."""
    await world.set_workspace_feature(WorkspaceFeature.VACATIONS, False)

    with pytest.raises(UnavailableForContextError):
        await a_vacation(world)
