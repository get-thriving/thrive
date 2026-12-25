"""Tests for carrying activities over from another time plan."""

import dataclasses

import pytest
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    plan_chore_stacks,
    plan_chores,
)
from jupiter.core.apps.chores.use_case.suspend import (
    ChoreSuspendArgs,
    ChoreSuspendUseCase,
)
from jupiter.core.apps.habits.sub.habit.use_case.suspend import (
    HabitSuspendArgs,
    HabitSuspendUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    plan_habit_stacks,
    plan_habits,
)
from jupiter.core.apps.time_plans.root import TimePlan
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.time_plans.testing.builders import (
    a_time_plan,
    activities_of,
    plan_big_plans,
    plan_inbox_tasks,
    time_plan_link,
)
from jupiter.core.apps.time_plans.use_case.associate_with_activities import (
    TimePlanAssociateWithActivitiesArgs,
    TimePlanAssociateWithActivitiesResult,
    TimePlanAssociateWithActivitiesUseCase,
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
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan,
    a_big_plan_task,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError

_NEXT_SUNDAY = ADate.from_str("2026-06-28")


async def _carry_over(
    world: World,
    time_plan: TimePlan,
    other: TimePlan,
    *activities: TimePlanActivity,
    override_existing_dates: bool = False,
    as_user: EntityId | None = None,
) -> TimePlanAssociateWithActivitiesResult:
    return await world.execute(
        TimePlanAssociateWithActivitiesUseCase,
        TimePlanAssociateWithActivitiesArgs(
            ref_id=time_plan.ref_id,
            other_time_plan_ref_id=other.ref_id,
            activity_ref_ids=[a.ref_id for a in activities],
            kind=TimePlanActivityKind.MAKE_PROGRESS,
            feasability=TimePlanActivityFeasability.NICE_TO_HAVE,
            override_existing_dates=override_existing_dates,
        ),
        as_user=as_user,
    )


async def _task(world: World, ref_id: EntityId) -> InboxTask:
    async with world.uow() as uow:
        return await uow.get_for(InboxTask).load_by_id(ref_id)


async def _big_plan(world: World, ref_id: EntityId) -> BigPlan:
    async with world.uow() as uow:
        return await uow.get_for(BigPlan).load_by_id(ref_id)


async def test_activities_are_carried_over_as_asked(world: World) -> None:
    """Each target once, with the new kind and feasability."""
    this_week = await a_time_plan(world)
    next_week = await a_time_plan(world, RecurringTaskPeriod.WEEKLY, "2026-06-22")
    todo = await a_todo(world, "Call the bank")
    loose = await a_todo(world, "Buy milk")
    big_plan = await a_big_plan(world)
    habit = await a_habit(world)
    await world.execute(
        TimePlanAssociateWithTodoTasksUseCase,
        TimePlanAssociateWithTodoTasksArgs(
            ref_id=this_week.ref_id,
            todo_task_ref_ids=[todo.new_todo_task.ref_id],
            override_existing_dates=False,
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
    )
    await plan_inbox_tasks(world, this_week, loose.new_inbox_task.ref_id)
    await plan_big_plans(world, this_week, big_plan.ref_id)
    await plan_habits(world, this_week.ref_id, habit)
    old = [
        a
        for a in await activities_of(world, this_week)
        if not (
            a.is_target_inbox_task and a.target.ref_id != loose.new_inbox_task.ref_id
        )
    ]

    result = await _carry_over(world, next_week, this_week, *old)

    assert sorted(a.target.the_type for a in result.new_time_plan_activities) == [
        "BigPlan",
        "Habit",
        "InboxTask",
        "TodoTask",
    ]
    assert all(
        a.kind == TimePlanActivityKind.MAKE_PROGRESS
        and a.feasability == TimePlanActivityFeasability.NICE_TO_HAVE
        for a in result.new_time_plan_activities
    )
    # Their dates were set by the first plan, and are kept.
    assert (await _task(world, loose.new_inbox_task.ref_id)).due_date == (
        ADate.from_str("2026-06-21")
    )


async def test_dates_move_to_the_new_plan_when_asked(world: World) -> None:
    """For the inbox tasks, todos and big plans carried over."""
    this_week = await a_time_plan(world)
    next_week = await a_time_plan(world, RecurringTaskPeriod.WEEKLY, "2026-06-22")
    loose = await a_todo(world, "Buy milk")
    big_plan = await a_big_plan(world)
    old = [
        *await plan_inbox_tasks(world, this_week, loose.new_inbox_task.ref_id),
        *await plan_big_plans(world, this_week, big_plan.ref_id),
    ]

    await _carry_over(world, next_week, this_week, *old, override_existing_dates=True)

    assert (await _task(world, loose.new_inbox_task.ref_id)).due_date == _NEXT_SUNDAY
    moved = await _big_plan(world, big_plan.ref_id)
    assert moved.actionable_date == ADate.from_str("2026-06-22")
    assert moved.due_date == _NEXT_SUNDAY


async def test_a_task_of_a_big_plan_brings_the_big_plan_along(world: World) -> None:
    """As something to make progress on."""
    this_week = await a_time_plan(world)
    next_week = await a_time_plan(world, RecurringTaskPeriod.WEEKLY, "2026-06-22")
    big_plan = await a_big_plan(world)
    task = await a_big_plan_task(world, big_plan)
    old = await plan_inbox_tasks(world, this_week, task.ref_id)

    result = await _carry_over(world, next_week, this_week, *old)

    assert sorted(a.target.the_type for a in result.new_time_plan_activities) == [
        "BigPlan",
        "InboxTask",
    ]


async def test_a_longer_plan_takes_only_the_big_plans(world: World) -> None:
    """The rest needs a daily or weekly one; a suspended habit stays behind too."""
    this_week = await a_time_plan(world)
    next_week = await a_time_plan(world, RecurringTaskPeriod.WEEKLY, "2026-06-22")
    month = await a_time_plan(world, RecurringTaskPeriod.MONTHLY, "2026-07-01")
    loose = await a_todo(world)
    big_plan = await a_big_plan(world)
    habit = await a_habit(world)
    await plan_habits(world, this_week.ref_id, habit)
    old = [
        *await plan_inbox_tasks(world, this_week, loose.new_inbox_task.ref_id),
        *await plan_big_plans(world, this_week, big_plan.ref_id),
        *[a for a in await activities_of(world, this_week) if a.is_target_habit],
    ]
    await world.execute(HabitSuspendUseCase, HabitSuspendArgs(ref_id=habit.ref_id))

    into_month = await _carry_over(world, month, this_week, *old)
    into_week = await _carry_over(world, next_week, this_week, *old)

    assert [a.target.the_type for a in into_month.new_time_plan_activities] == [
        "BigPlan"
    ]
    assert sorted(a.target.the_type for a in into_week.new_time_plan_activities) == [
        "BigPlan",
        "InboxTask",
    ]


async def test_what_cannot_be_carried_over_is_refused(world: World) -> None:
    """No activities, or ones that are not in the plan they are said to be from."""
    this_week = await a_time_plan(world)
    next_week = await a_time_plan(world, RecurringTaskPeriod.WEEKLY, "2026-06-22")
    elsewhere = await a_time_plan(world, RecurringTaskPeriod.DAILY, "2026-06-16")
    todo = await a_todo(world)
    old = await plan_inbox_tasks(world, elsewhere, todo.new_inbox_task.ref_id)

    with pytest.raises(InputValidationError, match="You must specifiy"):
        await _carry_over(world, next_week, this_week)
    with pytest.raises(InputValidationError, match="is not in the time plan"):
        await _carry_over(world, next_week, this_week, *old)

    assert await activities_of(world, next_week) == []


async def test_a_task_one_cannot_change_is_not_carried_over(world: World) -> None:
    """Even from a plan one may write: what it is for belongs to someone else."""
    bob = await another_user(world)
    adas_plan = await a_time_plan(world)
    bobs_plan = await a_time_plan(
        world, RecurringTaskPeriod.WEEKLY, "2026-06-22", as_user=bob
    )
    await invite(world, time_plan_link(adas_plan), bob, level=AccessLevel.WRITER)
    todo = await a_todo(world)
    old = await plan_inbox_tasks(world, adas_plan, todo.new_inbox_task.ref_id)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _carry_over(
            world, bobs_plan, adas_plan, *old, override_existing_dates=True, as_user=bob
        )

    assert (await _task(world, todo.new_inbox_task.ref_id)).due_date == (
        ADate.from_str("2026-06-21")
    )
    assert await activities_of(world, bobs_plan) == []


async def test_stacks_and_chores_are_carried_over(world: World) -> None:
    """A suspended chore stays behind."""
    this_week = await a_time_plan(world)
    next_week = await a_time_plan(world, RecurringTaskPeriod.WEEKLY, "2026-06-22")
    habit = await a_habit(world)
    chore = await a_chore(world)
    resting = await a_chore(world, "Wash the car")
    await plan_habit_stacks(
        world, this_week.ref_id, await a_habit_stack(world, "Morning", habit)
    )
    await plan_chores(world, this_week.ref_id, chore, resting)
    await plan_chore_stacks(
        world, this_week.ref_id, await a_chore_stack(world, "Cleaning", chore)
    )
    old = [
        a for a in await activities_of(world, this_week) if not a.is_target_inbox_task
    ]
    await world.execute(ChoreSuspendUseCase, ChoreSuspendArgs(ref_id=resting.ref_id))

    result = await _carry_over(world, next_week, this_week, *old)

    assert sorted(
        (a.target.the_type, a.target.ref_id) for a in result.new_time_plan_activities
    ) == sorted(
        (a.target.the_type, a.target.ref_id)
        for a in old
        if a.target.ref_id != resting.ref_id or not a.is_target_chore
    )


async def test_the_task_of_a_todo_moves_to_the_new_plan_when_asked(
    world: World,
) -> None:
    """Its due date is the new plan's end."""
    this_week = await a_time_plan(world)
    next_week = await a_time_plan(world, RecurringTaskPeriod.WEEKLY, "2026-06-22")
    todo = await a_todo(world)
    await world.execute(
        TimePlanAssociateWithTodoTasksUseCase,
        TimePlanAssociateWithTodoTasksArgs(
            ref_id=this_week.ref_id,
            todo_task_ref_ids=[todo.new_todo_task.ref_id],
            override_existing_dates=False,
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
    )
    old = [a for a in await activities_of(world, this_week) if a.is_target_todo_task]

    await _carry_over(world, next_week, this_week, *old, override_existing_dates=True)

    assert (await _task(world, todo.new_inbox_task.ref_id)).due_date == _NEXT_SUNDAY


@pytest.mark.parametrize("had_dates", [True, False])
async def test_a_task_alone_brings_its_big_plan_into_the_new_plan(
    world: World, had_dates: bool
) -> None:
    """With the new plan's dates, if it has none."""
    this_week = await a_time_plan(world)
    next_week = await a_time_plan(world, RecurringTaskPeriod.WEEKLY, "2026-06-22")
    big_plan = await a_big_plan(world)
    task = await a_big_plan_task(world, big_plan)
    old = [
        a
        for a in await plan_inbox_tasks(world, this_week, task.ref_id)
        if a.is_target_inbox_task
    ]
    if not had_dates:
        async with world.uow() as uow:
            dated = await uow.get_for(BigPlan).load_by_id(big_plan.ref_id)
            await uow.get_for(BigPlan).save(
                dataclasses.replace(dated, actionable_date=None, due_date=None)
            )

    result = await _carry_over(world, next_week, this_week, *old)

    assert sorted(a.target.the_type for a in result.new_time_plan_activities) == [
        "BigPlan",
        "InboxTask",
    ]
    moved = await _big_plan(world, big_plan.ref_id)
    assert moved.actionable_date == ADate.from_str(
        "2026-06-15" if had_dates else "2026-06-22"
    )
