"""Tests for finding the habit stacks that suit a time plan."""

import pytest
from jupiter.core.apps.habits.sub.habit.use_case.suspend import (
    HabitSuspendArgs,
    HabitSuspendUseCase,
)
from jupiter.core.apps.habits.sub.stack.use_case.find_suitable_for_time_plan import (
    HabitStackFindSuitableForTimePlanArgs,
    HabitStackFindSuitableForTimePlanResult,
    HabitStackFindSuitableForTimePlanUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    tasks_of,
)
from jupiter.core.apps.life_plan.testing.builders import the_root_aspect
from jupiter.core.apps.time_plans.testing.builders import a_weekly_time_plan
from jupiter.core.apps.time_plans.use_case.create import (
    TimePlanCreateArgs,
    TimePlanCreateUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import put_task_in_status
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


async def _find(
    world: World, time_plan_ref_id: EntityId
) -> HabitStackFindSuitableForTimePlanResult:
    return await world.execute(
        HabitStackFindSuitableForTimePlanUseCase,
        HabitStackFindSuitableForTimePlanArgs(time_plan_ref_id=time_plan_ref_id),
    )


async def test_each_stack_says_whether_its_habits_fit_the_plan(
    world: World,
) -> None:
    """Whether any would make a task in it, and whether any has one left undone."""
    undone = await a_habit(world, "Read a book")
    busy = await a_habit_stack(world, "Busy", undone)
    done = await a_habit(world, "Take out the bins")
    (task,) = await tasks_of(world, done)
    await put_task_in_status(world, task, InboxTaskStatus.DONE)
    finished = await a_habit_stack(world, "Finished", done)
    suspended = await a_habit(world, "Dust the shelves")
    await world.execute(HabitSuspendUseCase, HabitSuspendArgs(ref_id=suspended.ref_id))
    resting = await a_habit_stack(world, "Resting", suspended)
    empty = await a_habit_stack(world, "Empty")
    time_plan_ref_id = await a_weekly_time_plan(world)

    result = await _find(world, time_plan_ref_id)

    entries = {entry.habit_stack.ref_id: entry for entry in result.entries}
    assert [it.ref_id for it in entries[busy.ref_id].habits] == [undone.ref_id]
    assert entries[busy.ref_id].would_generate_in_time_plan
    assert entries[busy.ref_id].has_uncompleted_historical_inbox_tasks
    assert entries[finished.ref_id].would_generate_in_time_plan
    assert not entries[finished.ref_id].has_uncompleted_historical_inbox_tasks
    assert not entries[resting.ref_id].would_generate_in_time_plan
    assert entries[empty.ref_id].habits == []
    assert not entries[empty.ref_id].would_generate_in_time_plan
    assert entries[busy.ref_id].aspect == await the_root_aspect(world)


async def test_no_stacks_make_no_entries(world: World) -> None:
    """There is nothing to suit."""
    time_plan_ref_id = await a_weekly_time_plan(world)

    assert (await _find(world, time_plan_ref_id)).entries == []


async def test_stacks_without_habits_need_no_task_lookups(world: World) -> None:
    """And without a life plan there are no aspects."""
    await a_habit_stack(world)
    time_plan_ref_id = await a_weekly_time_plan(world)
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    (entry,) = (await _find(world, time_plan_ref_id)).entries

    assert entry.aspect is None
    assert not entry.has_uncompleted_historical_inbox_tasks


async def test_only_daily_or_weekly_plans_take_habit_stacks(world: World) -> None:
    """A monthly one is refused."""
    result = await world.execute(
        TimePlanCreateUseCase,
        TimePlanCreateArgs(
            right_now=world.time.get_current_date(),
            period=RecurringTaskPeriod.MONTHLY,
        ),
    )

    with pytest.raises(InputValidationError, match="daily or weekly"):
        await _find(world, result.new_time_plan.ref_id)
