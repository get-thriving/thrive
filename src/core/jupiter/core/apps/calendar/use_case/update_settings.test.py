"""Tests for changing the settings of the calendar."""

import pytest
from jupiter.core.apps.calendar.use_case.update_settings import (
    CalendarUpdateSettingsArgs,
    CalendarUpdateSettingsUseCase,
)
from jupiter.core.apps.schedule.domain import ScheduleDomain
from jupiter.core.common.timezone import Timezone
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError


async def _timezones(world: World) -> list[Timezone]:
    async with world.uow() as uow:
        domain = await uow.get_for(ScheduleDomain).load_by_parent(
            world.workspace_ref_id
        )
    return domain.additional_timezones


async def _update(world: World, action: UpdateAction[list[Timezone]]) -> None:
    await world.execute(
        CalendarUpdateSettingsUseCase,
        CalendarUpdateSettingsArgs(additional_timezones=action),
    )


async def test_the_extra_timezones_are_set_and_cleared(world: World) -> None:
    """On the workspace's schedule."""
    await _update(world, UpdateAction.change_to([Timezone("Asia/Tokyo")]))
    assert await _timezones(world) == [Timezone("Asia/Tokyo")]

    await _update(world, UpdateAction.change_to([]))
    assert await _timezones(world) == []


async def test_nothing_asked_changes_nothing(world: World) -> None:
    """The timezones set stay."""
    await _update(world, UpdateAction.change_to([Timezone("Asia/Tokyo")]))

    await _update(world, UpdateAction.do_nothing())

    assert await _timezones(world) == [Timezone("Asia/Tokyo")]


async def test_they_cannot_be_set_without_the_schedule(world: World) -> None:
    """A workspace that turned it off has no calendar."""
    await world.set_workspace_feature(WorkspaceFeature.SCHEDULE, False)

    with pytest.raises(UnavailableForContextError):
        await _update(world, UpdateAction.change_to([Timezone("Asia/Tokyo")]))
