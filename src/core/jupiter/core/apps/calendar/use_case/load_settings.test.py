"""Tests for loading the settings of the calendar."""

import pytest
from jupiter.core.apps.calendar.use_case.load_settings import (
    CalendarLoadSettingsArgs,
    CalendarLoadSettingsUseCase,
)
from jupiter.core.apps.calendar.use_case.update_settings import (
    CalendarUpdateSettingsArgs,
    CalendarUpdateSettingsUseCase,
)
from jupiter.core.common.timezone import Timezone
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_new_calendar_has_no_extra_timezones(world: World) -> None:
    """Just the workspace's own."""
    result = await world.execute(
        CalendarLoadSettingsUseCase, CalendarLoadSettingsArgs()
    )

    assert result.additional_timezones == []


async def test_the_extra_timezones_set_are_loaded(world: World) -> None:
    """In the order they were given."""
    zones = [Timezone("Asia/Tokyo"), Timezone("America/New_York")]
    await world.execute(
        CalendarUpdateSettingsUseCase,
        CalendarUpdateSettingsArgs(additional_timezones=UpdateAction.change_to(zones)),
    )

    result = await world.execute(
        CalendarLoadSettingsUseCase, CalendarLoadSettingsArgs()
    )

    assert result.additional_timezones == zones


async def test_they_are_not_there_without_the_schedule(world: World) -> None:
    """A workspace that turned it off has no calendar."""
    await world.set_workspace_feature(WorkspaceFeature.SCHEDULE, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(CalendarLoadSettingsUseCase, CalendarLoadSettingsArgs())
