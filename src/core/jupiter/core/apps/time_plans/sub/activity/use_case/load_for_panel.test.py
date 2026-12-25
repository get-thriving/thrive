"""Tests for loading what the activity panel of a time plan shows."""

import dataclasses
from collections.abc import Awaitable, Callable

import pytest
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    plan_chore_stacks,
    plan_chores,
)
from jupiter.core.apps.chores.testing.builders import tasks_of as chore_tasks_of
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    plan_habit_stacks,
    plan_habits,
)
from jupiter.core.apps.habits.testing.builders import tasks_of as habit_tasks_of
from jupiter.core.apps.time_plans.root import TimePlan
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.time_plans.sub.activity.use_case.load_for_panel import (
    RECENTLY_DONE_DAYS,
    TimePlanActivityLoadForPanelArgs,
    TimePlanActivityLoadForPanelResult,
    TimePlanActivityLoadForPanelUseCase,
)
from jupiter.core.apps.time_plans.testing.builders import (
    a_time_plan,
    activities_of,
    plan_big_plans,
    plan_inbox_tasks,
    time_plan_link,
)
from jupiter.core.apps.todo.testing.builders import a_todo, plan_todos
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan_task,
    put_task_in_status,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.use_case import UnavailableForContextError

_DAILY = RecurringTaskPeriod.DAILY


async def _load(
    world: World,
    activity: TimePlanActivity,
    *,
    as_user: EntityId | None = None,
) -> TimePlanActivityLoadForPanelResult:
    return await world.execute(
        TimePlanActivityLoadForPanelUseCase,
        TimePlanActivityLoadForPanelArgs(ref_id=activity.ref_id, allow_archived=None),
        as_user=as_user,
    )


async def _done_days_ago(world: World, task: InboxTask, days: int) -> None:
    done = await put_task_in_status(world, task, InboxTaskStatus.DONE)
    long_ago = world.time.get_current_time().value.subtract(days=days)
    async with world.uow() as uow:
        await uow.get_for(InboxTask).save(
            dataclasses.replace(
                done, completed_time=Timestamp.from_date_and_time(long_ago)
            )
        )


async def test_a_big_plan_shows_what_is_left_and_what_was_done_lately(
    world: World,
) -> None:
    """Not what was done long ago."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    long_done = await a_big_plan_task(world, big_plan)
    await _done_days_ago(world, long_done, RECENTLY_DONE_DAYS + 1)
    left = await a_big_plan_task(world, big_plan)
    lately_done = await a_big_plan_task(world, big_plan)
    await put_task_in_status(world, lately_done, InboxTaskStatus.DONE)
    [activity] = await plan_big_plans(world, plan, big_plan.ref_id)

    result = await _load(world, activity)

    assert result.target_big_plan is not None
    assert result.target_big_plan.ref_id == big_plan.ref_id
    assert result.target_big_plan_info is not None
    assert {t.ref_id for t in result.target_big_plan_info.inbox_tasks} == {
        left.ref_id,
        lately_done.ref_id,
    }
    assert result.stack_inbox_tasks == []


async def test_an_inbox_task_and_a_chore_show_what_is_left(world: World) -> None:
    """A done task of the chore is left out."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    task = await a_big_plan_task(world, big_plan)
    dust = await a_chore(world, "Dust")
    [dust_task] = await chore_tasks_of(world, dust)
    await put_task_in_status(world, dust_task, InboxTaskStatus.DONE)
    [task_activity] = [
        a
        for a in await plan_inbox_tasks(world, plan, task.ref_id)
        if a.is_target_inbox_task
    ]
    await plan_chores(world, plan.ref_id, dust)
    [chore_activity] = [
        a for a in await activities_of(world, plan) if a.is_target_chore
    ]

    for_task = await _load(world, task_activity)
    for_chore = await _load(world, chore_activity)

    assert for_task.target_inbox_task_info is not None
    assert for_task.target_inbox_task_info.inbox_task.ref_id == task.ref_id
    assert for_chore.target_chore_info is not None
    assert for_chore.target_chore_info.chore.ref_id == dust.ref_id
    assert for_chore.target_chore_info.inbox_tasks == []


async def test_a_habit_stack_shows_the_tasks_left_of_its_members(
    world: World,
) -> None:
    """The done ones are left out."""
    plan = await a_time_plan(world)
    stretch = await a_habit(world, "Stretch", period=_DAILY)
    read = await a_habit(world, "Read", period=_DAILY)
    stack = await a_habit_stack(world, "Morning routine", stretch, read, period=_DAILY)
    await plan_habit_stacks(world, plan.ref_id, stack)
    [stack_activity] = [
        a for a in await activities_of(world, plan) if a.is_target_habit_stack
    ]
    member_tasks = await habit_tasks_of(world, stretch) + await habit_tasks_of(
        world, read
    )
    done = member_tasks[0]
    await put_task_in_status(world, done, InboxTaskStatus.DONE)

    result = await _load(world, stack_activity)

    assert result.target_habit_stack_info is not None
    assert {h.ref_id for h in result.target_habit_stack_info.habits} == {
        stretch.ref_id,
        read.ref_id,
    }
    assert {t.ref_id for t in result.stack_inbox_tasks} == {
        t.ref_id for t in member_tasks if t.ref_id != done.ref_id
    }


async def test_a_reader_of_the_plan_loads_it_and_a_stranger_does_not(
    world: World,
) -> None:
    """With its target."""
    bob = await another_user(world, "Bob")
    carol = await another_user(world, "Carol", "carol@example.com")
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    [activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    await invite(world, time_plan_link(plan), bob, level=AccessLevel.READER)

    result = await _load(world, activity, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, activity, as_user=carol)

    assert result.target_big_plan is not None


async def test_a_target_whose_feature_is_off_is_left_out(world: World) -> None:
    """The activity is still loaded."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    [activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    await world.set_workspace_feature(WorkspaceFeature.BIG_PLANS, False)

    result = await _load(world, activity)

    assert result.time_plan_activity.ref_id == activity.ref_id
    assert result.target_big_plan is None


async def test_time_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    [activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    await world.set_workspace_feature(WorkspaceFeature.TIME_PLANS, False)

    with pytest.raises(UnavailableForContextError):
        await _load(world, activity)


async def _plan_a_todo(world: World, plan: TimePlan) -> None:
    await plan_todos(world, plan.ref_id, (await a_todo(world)).new_todo_task)


async def _plan_a_habit(world: World, plan: TimePlan) -> None:
    await plan_habits(world, plan.ref_id, await a_habit(world, "Read", period=_DAILY))


async def _plan_a_habit_stack(world: World, plan: TimePlan) -> None:
    await plan_habit_stacks(
        world, plan.ref_id, await a_habit_stack(world, "Empty", period=_DAILY)
    )


async def _plan_a_chore(world: World, plan: TimePlan) -> None:
    await plan_chores(world, plan.ref_id, await a_chore(world))


async def _plan_a_chore_stack(world: World, plan: TimePlan) -> None:
    chore = await a_chore(world)
    await plan_chore_stacks(
        world, plan.ref_id, await a_chore_stack(world, "Cleaning", chore)
    )


@pytest.mark.parametrize(
    ("kind", "plan_it", "feature"),
    [
        ("TodoTask", _plan_a_todo, WorkspaceFeature.TODO_TASK),
        ("Habit", _plan_a_habit, WorkspaceFeature.HABITS),
        ("HabitStack", _plan_a_habit_stack, WorkspaceFeature.HABITS),
        ("Chore", _plan_a_chore, WorkspaceFeature.CHORES),
        ("ChoreStack", _plan_a_chore_stack, WorkspaceFeature.CHORES),
    ],
)
async def test_each_kind_of_target_shows_while_its_feature_is_on(
    world: World,
    kind: str,
    plan_it: Callable[[World, TimePlan], Awaitable[None]],
    feature: WorkspaceFeature,
) -> None:
    """With the tasks left of a stack's members, none for an empty stack."""
    plan = await a_time_plan(world)
    await plan_it(world, plan)
    [activity] = [
        a for a in await activities_of(world, plan) if a.target.the_type == kind
    ]

    def _infos(result: TimePlanActivityLoadForPanelResult) -> list[object]:
        return [
            info
            for info in (
                result.target_todo_task_info,
                result.target_habit_info,
                result.target_habit_stack_info,
                result.target_chore_info,
                result.target_chore_stack_info,
            )
            if info is not None
        ]

    result = await _load(world, activity)
    assert len(_infos(result)) == 1
    assert len(result.stack_inbox_tasks) == (1 if kind == "ChoreStack" else 0)

    await world.set_workspace_feature(feature, False)
    assert _infos(await _load(world, activity)) == []
