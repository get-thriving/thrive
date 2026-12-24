"""Tests for loading a block of time in a day."""

from collections.abc import Awaitable, Callable

import pytest
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.calendar.testing.builders import a_block
from jupiter.core.apps.chores.testing.builders import a_chore
from jupiter.core.apps.habits.testing.builders import a_habit
from jupiter.core.apps.time_plans.testing.builders import a_time_plan, plan_big_plans
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.archive import (
    TimeEventInDayBlockArchiveArgs,
    TimeEventInDayBlockArchiveUseCase,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.use_case.load import (
    TimeEventInDayBlockLoadArgs,
    TimeEventInDayBlockLoadUseCase,
)
from jupiter.core.common.sub.time_events.testing.builders import (
    a_big_plan_block,
    a_schedule_stream,
    an_event_in_day,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_block_comes_with_what_it_is_for(world: World) -> None:
    """A big plan's with its plan, an event's with its event."""
    block = await a_big_plan_block(world)
    block_ref_id, big_plan_ref_id = block.ref_id, block.owner.ref_id
    event = await an_event_in_day(world, await a_schedule_stream(world))

    for_plan = await world.execute(
        TimeEventInDayBlockLoadUseCase,
        TimeEventInDayBlockLoadArgs(ref_id=block_ref_id, allow_archived=None),
    )
    for_event = await world.execute(
        TimeEventInDayBlockLoadUseCase,
        TimeEventInDayBlockLoadArgs(
            ref_id=event.new_time_event_in_day_block.ref_id, allow_archived=None
        ),
    )

    assert for_plan.big_plan is not None
    assert for_plan.big_plan.ref_id == big_plan_ref_id
    assert for_plan.schedule_event is None
    assert for_event.schedule_event is not None
    assert for_event.schedule_event.ref_id == event.new_schedule_event_in_day.ref_id
    assert for_event.big_plan is None


async def test_an_archived_block_is_loaded_only_when_asked_for(world: World) -> None:
    """Otherwise it is not found."""
    block_ref_id = (await a_big_plan_block(world)).ref_id
    await world.execute(
        TimeEventInDayBlockArchiveUseCase,
        TimeEventInDayBlockArchiveArgs(ref_id=block_ref_id),
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            TimeEventInDayBlockLoadUseCase,
            TimeEventInDayBlockLoadArgs(ref_id=block_ref_id, allow_archived=False),
        )
    result = await world.execute(
        TimeEventInDayBlockLoadUseCase,
        TimeEventInDayBlockLoadArgs(ref_id=block_ref_id, allow_archived=True),
    )
    assert result.in_day_block.archived


async def test_another_user_cannot_load_my_block(world: World) -> None:
    """Not without what it is for being shared with them."""
    block_ref_id = (await a_big_plan_block(world)).ref_id
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TimeEventInDayBlockLoadUseCase,
            TimeEventInDayBlockLoadArgs(ref_id=block_ref_id, allow_archived=None),
            as_user=bob,
        )


async def _todo(world: World) -> EntityId:
    return (await a_todo(world)).new_todo_task.ref_id


async def _habit(world: World) -> EntityId:
    return (await a_habit(world)).ref_id


async def _chore(world: World) -> EntityId:
    return (await a_chore(world)).ref_id


async def _activity(world: World) -> EntityId:
    plan = await a_time_plan(world)
    [activity] = await plan_big_plans(world, plan, (await a_big_plan(world)).ref_id)
    return activity.ref_id


@pytest.mark.parametrize(
    ("owner_field", "make_owner", "result_field"),
    [
        ("todo_task_ref_id", _todo, "todo_task"),
        ("habit_ref_id", _habit, "habit"),
        ("chore_ref_id", _chore, "chore"),
        ("time_plan_activity_ref_id", _activity, "time_plan_activity"),
    ],
)
async def test_a_block_of_each_kind_comes_with_its_owner(
    world: World,
    owner_field: str,
    make_owner: Callable[[World], Awaitable[EntityId]],
    result_field: str,
) -> None:
    """And with nothing else."""
    owner_ref_id = await make_owner(world)
    block = await a_block(world, owner_field, owner_ref_id, "2026-06-15")

    result = await world.execute(
        TimeEventInDayBlockLoadUseCase,
        TimeEventInDayBlockLoadArgs(ref_id=block.ref_id, allow_archived=None),
    )

    owners = {
        field: getattr(result, field)
        for field in (
            "schedule_event",
            "big_plan",
            "todo_task",
            "habit",
            "chore",
            "time_plan_activity",
        )
        if getattr(result, field) is not None
    }
    assert list(owners) == [result_field]
    assert owners[result_field].ref_id == owner_ref_id
