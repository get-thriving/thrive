"""Tests for putting an activity of a time plan in the calendar."""

import pytest
from jupiter.core.apps.chores.testing.builders import chore_create_args
from jupiter.core.apps.chores.use_case.create import ChoreCreateUseCase
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.common.scheduling_params import Schedulability
from jupiter.core.common.sub.inbox_tasks.root import InboxTask, InboxTaskRepository
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_chore_task,
    plan_in_a_week,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.create_for_time_plan_activity import (
    TimeEventInDayBlockCreateForTimePlanActivityArgs,
    TimeEventInDayBlockCreateForTimePlanActivityUseCase,
)
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError


async def _activity_for(world: World, task: InboxTask) -> EntityId:
    time_plan_ref_id = await plan_in_a_week(world, task)
    async with world.uow() as uow:
        (activity,) = await uow.get_for(TimePlanActivity).find_all_generic(
            parent_ref_id=time_plan_ref_id,
            allow_archived=False,
            target=EntityLink.std("InboxTask", task.ref_id),
        )
    return activity.ref_id


def _args(
    activity_ref_id: EntityId,
) -> TimeEventInDayBlockCreateForTimePlanActivityArgs:
    return TimeEventInDayBlockCreateForTimePlanActivityArgs(
        time_plan_activity_ref_id=activity_ref_id,
        start_date=ADate.from_str("2026-06-16"),
        start_time_in_day=TimeInDay.from_parts(10, 0),
        duration_mins=60,
        buffer_before_mins=None,
        buffer_after_mins=None,
    )


async def test_a_schedulable_activity_gets_a_block(world: World) -> None:
    """Owned by the activity."""
    activity_ref_id = await _activity_for(world, await a_chore_task(world))

    result = await world.execute(
        TimeEventInDayBlockCreateForTimePlanActivityUseCase, _args(activity_ref_id)
    )

    assert result.new_time_event.owner == EntityLink.std(
        NamedEntityTag.TIME_PLAN_ACTIVITY.value, activity_ref_id
    )


async def test_an_activity_its_source_keeps_off_the_calendar_gets_none(
    world: World,
) -> None:
    """The source of the task says whether it can be scheduled."""
    chore = (
        await world.execute(
            ChoreCreateUseCase,
            chore_create_args(schedulability=Schedulability.NOT_SCHEDULABLE),
        )
    ).new_chore
    async with world.uow() as uow:
        (task,) = await uow.get(InboxTaskRepository).find_all_for_owner_created_desc(
            EntityLink.std(NamedEntityTag.CHORE.value, chore.ref_id)
        )
    activity_ref_id = await _activity_for(world, task)

    with pytest.raises(InputValidationError, match="not schedulable"):
        await world.execute(
            TimeEventInDayBlockCreateForTimePlanActivityUseCase, _args(activity_ref_id)
        )
