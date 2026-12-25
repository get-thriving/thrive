"""Tests for archiving a time plan activity."""

import pytest
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    plan_habit_stacks,
)
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.time_plans.sub.activity.use_case.archive import (
    TimePlanActivityArchiveArgs,
    TimePlanActivityArchiveResult,
    TimePlanActivityArchiveUseCase,
)
from jupiter.core.apps.time_plans.testing.builders import (
    a_time_plan,
    activities_of,
    plan_big_plans,
    plan_inbox_tasks,
    time_plan_link,
)
from jupiter.core.apps.time_plans.use_case.associate_with_todo_tasks import (
    TimePlanAssociateWithTodoTasksArgs,
    TimePlanAssociateWithTodoTasksUseCase,
)
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan_task
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError

_DAILY = RecurringTaskPeriod.DAILY


async def _archive(
    world: World, activity: TimePlanActivity, *, as_user: EntityId | None = None
) -> TimePlanActivityArchiveResult:
    return await world.execute(
        TimePlanActivityArchiveUseCase,
        TimePlanActivityArchiveArgs(ref_id=activity.ref_id),
        as_user=as_user,
    )


def _archived(activities: list[TimePlanActivity]) -> set[EntityId]:
    return {activity.ref_id for activity in activities if activity.archived}


async def test_a_big_plan_goes_with_its_tasks_in_that_plan_only(world: World) -> None:
    """The same tasks in another plan stay, as does the big plan itself."""
    plan = await a_time_plan(world)
    other_plan = await a_time_plan(world, right_now="2026-06-22")
    big_plan = await a_big_plan(world, "Move house")
    task = await a_big_plan_task(world, big_plan)
    [big_plan_activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    [task_activity] = await plan_inbox_tasks(world, plan, task.ref_id)
    [other_task_activity] = [
        a
        for a in await plan_inbox_tasks(world, other_plan, task.ref_id)
        if a.is_target_inbox_task
    ]

    result = await _archive(world, big_plan_activity)

    assert {a.ref_id for a in result.archived_time_plan_activities} == {
        big_plan_activity.ref_id,
        task_activity.ref_id,
    }
    assert all(a.archived for a in result.archived_time_plan_activities)
    assert _archived(await activities_of(world, plan)) == {
        big_plan_activity.ref_id,
        task_activity.ref_id,
    }
    assert other_task_activity.ref_id not in _archived(
        await activities_of(world, other_plan)
    )


async def test_a_todo_goes_with_its_task(world: World) -> None:
    """Planned by hand next to it."""
    plan = await a_time_plan(world)
    todo = await a_todo(world, "Buy milk")
    todo_result = await world.execute(
        TimePlanAssociateWithTodoTasksUseCase,
        TimePlanAssociateWithTodoTasksArgs(
            ref_id=plan.ref_id,
            todo_task_ref_ids=[todo.new_todo_task.ref_id],
            override_existing_dates=False,
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
    )
    [todo_activity] = todo_result.new_time_plan_activities
    [task_activity] = await plan_inbox_tasks(world, plan, todo.new_inbox_task.ref_id)

    await _archive(world, todo_activity)

    assert _archived(await activities_of(world, plan)) == {
        todo_activity.ref_id,
        task_activity.ref_id,
    }


async def test_a_habit_stack_goes_with_its_habits_and_their_tasks(
    world: World,
) -> None:
    """Everything planning the stack brought in."""
    plan = await a_time_plan(world)
    stretch = await a_habit(world, "Stretch", period=_DAILY)
    read = await a_habit(world, "Read", period=_DAILY)
    stack = await a_habit_stack(world, "Morning routine", stretch, read, period=_DAILY)
    await plan_habit_stacks(world, plan.ref_id, stack)
    activities = await activities_of(world, plan)
    [stack_activity] = [a for a in activities if a.is_target_habit_stack]

    result = await _archive(world, stack_activity)

    assert len(result.archived_time_plan_activities) == len(activities) == 1 + 2 + 14
    assert _archived(await activities_of(world, plan)) == {a.ref_id for a in activities}


async def test_a_lone_inbox_task_goes_alone(world: World) -> None:
    """Archiving it once more is refused as for any archived entity."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    task = await a_big_plan_task(world, big_plan)
    [big_plan_activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    [task_activity] = await plan_inbox_tasks(world, plan, task.ref_id)

    result = await _archive(world, task_activity)

    assert [a.ref_id for a in result.archived_time_plan_activities] == [
        task_activity.ref_id
    ]
    assert big_plan_activity.ref_id not in _archived(await activities_of(world, plan))


async def test_only_a_writer_of_the_plan_archives_its_activities(
    world: World,
) -> None:
    """A reader is refused."""
    bob = await another_user(world, "Bob")
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    [activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    await invite(world, time_plan_link(plan), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _archive(world, activity, as_user=bob)

    assert _archived(await activities_of(world, plan)) == set()


async def test_time_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    [activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    await world.set_workspace_feature(WorkspaceFeature.TIME_PLANS, False)

    with pytest.raises(UnavailableForContextError):
        await _archive(world, activity)
