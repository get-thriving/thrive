"""Tests for changing the settings of the working memory."""

from typing import Any

import pytest
from jupiter.core.apps.working_mem.testing.builders import (
    store_cleanup_task,
    the_collection,
)
from jupiter.core.apps.working_mem.use_case.update_settings import (
    WorkingMemUpdateSettingsArgs,
    WorkingMemUpdateSettingsUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import Schedulability, SchedulingParams
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError


async def _update(world: World, **changes: Any) -> None:
    fields: dict[str, Any] = {
        name: UpdateAction.do_nothing()
        for name in (
            "generation_period",
            "schedulability",
            "scheduling_event_duration_mins",
            "scheduling_event_count",
        )
    }
    fields.update({name: UpdateAction.change_to(v) for name, v in changes.items()})
    await world.execute(
        WorkingMemUpdateSettingsUseCase, WorkingMemUpdateSettingsArgs(**fields)
    )


async def _load(world: World, ref_id: EntityId) -> InboxTask:
    async with world.uow() as uow:
        return await uow.get_for(InboxTask).load_by_id(ref_id, allow_archived=True)


async def test_the_clean_up_tasks_follow_a_new_period(world: World) -> None:
    """Each is named and due by the period it was made for, now in the new one."""
    task = await store_cleanup_task(world, world.time.get_current_time())

    await _update(world, generation_period=RecurringTaskPeriod.WEEKLY)
    weekly = await _load(world, task.ref_id)
    await _update(world, generation_period=RecurringTaskPeriod.DAILY)
    daily = await _load(world, task.ref_id)

    assert (await the_collection(world)).generation_period == RecurringTaskPeriod.DAILY
    assert str(weekly.name) == "Cleanup WorkingMem.txt 2026:W25"
    assert weekly.due_date == ADate.from_str("2026-06-21")
    assert weekly.recurring_timeline == "2026,Q2,Jun,W25"
    assert str(daily.name) == "Cleanup WorkingMem.txt 2026:Jun15"
    assert daily.due_date == ADate.from_str("2026-06-15")
    assert daily.recurring_timeline == "2026,Q2,Jun,W25,D1"


async def test_the_clean_up_tasks_stay_when_the_period_stays(world: World) -> None:
    """Changing only the scheduling leaves them alone."""
    task = await store_cleanup_task(world, world.time.get_current_time())

    await _update(world, schedulability=Schedulability.NOT_SCHEDULABLE)

    assert await _load(world, task.ref_id) == task
    assert (
        await the_collection(world)
    ).cleanup_task_scheduling_params == SchedulingParams.not_schedulable()


async def test_the_scheduling_of_the_clean_up_changes(world: World) -> None:
    """Its event length and count."""
    await _update(
        world,
        schedulability=Schedulability.SCHEDULABLE,
        scheduling_event_duration_mins=45,
        scheduling_event_count=2,
    )

    params = (await the_collection(world)).cleanup_task_scheduling_params
    assert params.schedulability == Schedulability.SCHEDULABLE
    assert params.event_duration_mins == 45
    assert params.event_count == 2


async def test_a_longer_period_is_refused(world: World) -> None:
    """Only daily and weekly."""
    with pytest.raises(InputValidationError, match="Invalid period"):
        await _update(world, generation_period=RecurringTaskPeriod.MONTHLY)

    assert (await the_collection(world)).generation_period == RecurringTaskPeriod.DAILY


async def test_it_needs_the_life_plan(world: World) -> None:
    """As well as the working memory."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _update(world, generation_period=RecurringTaskPeriod.WEEKLY)
