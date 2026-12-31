"""Tests for putting habits in a time plan."""

import pytest
from jupiter.core.apps.habits.sub.habit.use_case.suspend import (
    HabitSuspendArgs,
    HabitSuspendUseCase,
)
from jupiter.core.apps.habits.testing.builders import a_habit, habit_link
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.testing.builders import (
    a_time_plan,
    activities_of,
    time_plan_link,
)
from jupiter.core.apps.time_plans.use_case.associate_with_habits import (
    TimePlanAssociateWithHabitsArgs,
    TimePlanAssociateWithHabitsResult,
    TimePlanAssociateWithHabitsUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.testing.builders import store_habit_task
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


async def _associate(
    world: World,
    time_plan_ref_id: EntityId,
    *habit_ref_ids: EntityId,
    as_user: EntityId | None = None,
) -> TimePlanAssociateWithHabitsResult:
    return await world.execute(
        TimePlanAssociateWithHabitsUseCase,
        TimePlanAssociateWithHabitsArgs(
            ref_id=time_plan_ref_id,
            habit_ref_ids=list(habit_ref_ids),
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
        as_user=as_user,
    )


async def test_a_habit_comes_with_its_tasks_in_the_plan(world: World) -> None:
    """A daily one in a weekly plan has one for each day of it, made as needed."""
    plan = await a_time_plan(world)
    habit = await a_habit(world, "Stretch", period=RecurringTaskPeriod.DAILY)

    result = await _associate(world, plan.ref_id, habit.ref_id)

    assert [a.target for a in result.new_time_plan_activities][:1] == [
        habit_link(habit)
    ]
    activities = await activities_of(world, plan)
    assert len([a for a in activities if a.is_target_habit]) == 1
    assert len([a for a in activities if a.is_target_inbox_task]) == 7


async def test_planning_a_habit_again_is_no_change(world: World) -> None:
    """Neither it nor its tasks are doubled."""
    plan = await a_time_plan(world)
    habit = await a_habit(world)
    await _associate(world, plan.ref_id, habit.ref_id)
    before = await activities_of(world, plan)

    again = await _associate(world, plan.ref_id, habit.ref_id)

    assert again.new_time_plan_activities == []
    assert await activities_of(world, plan) == before


async def test_a_suspended_habit_is_left_out(world: World) -> None:
    """It makes no tasks."""
    plan = await a_time_plan(world)
    habit = await a_habit(world)
    await world.execute(HabitSuspendUseCase, HabitSuspendArgs(ref_id=habit.ref_id))

    result = await _associate(world, plan.ref_id, habit.ref_id)

    assert result.new_time_plan_activities == []
    assert not any(a.is_target_habit for a in await activities_of(world, plan))


async def test_what_cannot_be_planned_is_refused(world: World) -> None:
    """No habits, or a plan too long for them."""
    plan = await a_time_plan(world)
    monthly = await a_time_plan(world, RecurringTaskPeriod.MONTHLY)
    habit = await a_habit(world)

    with pytest.raises(InputValidationError, match="You must specifiy"):
        await _associate(world, plan.ref_id)
    with pytest.raises(InputValidationError, match="daily or weekly"):
        await _associate(world, monthly.ref_id, habit.ref_id)


async def test_a_habit_one_reads_is_planned_one_never_saw_is_not(
    world: World,
) -> None:
    """And a plan one only reads takes nothing."""
    bob = await another_user(world)
    bobs_plan = await a_time_plan(world, as_user=bob)
    adas_plan = await a_time_plan(world)
    await invite(world, time_plan_link(adas_plan), bob)
    shared = await a_habit(world, "Shared")
    private = await a_habit(world, "Private")
    await invite(world, habit_link(shared), bob)

    result = await _associate(world, bobs_plan.ref_id, shared.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(world, bobs_plan.ref_id, private.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(world, adas_plan.ref_id, shared.ref_id, as_user=bob)

    assert result.new_time_plan_activities[0].target == habit_link(shared)
    assert not any(
        a.target == habit_link(private) for a in await activities_of(world, bobs_plan)
    )


async def test_a_task_outside_the_plan_is_left_out_of_it(world: World) -> None:
    """Due after the week of the plan."""
    plan = await a_time_plan(world)
    habit = await a_habit(world)
    later = await store_habit_task(
        world, habit.ref_id, at=world.time.get_current_time()
    )

    await _associate(world, plan.ref_id, habit.ref_id)

    targets = [a.target.ref_id for a in await activities_of(world, plan)]
    assert later.ref_id not in targets


async def test_a_task_without_dates_is_left_out_of_the_plan(world: World) -> None:
    """Its dates were taken off it: it is in no interval."""
    plan = await a_time_plan(world)
    habit = await a_habit(world)
    task = await store_habit_task(world, habit.ref_id, at=world.time.get_current_time())
    async with world.uow() as uow:
        await uow.get_for(InboxTask).save(
            task.update(
                world.domain_context(),
                name=UpdateAction.do_nothing(),
                status=UpdateAction.do_nothing(),
                is_key=UpdateAction.do_nothing(),
                actionable_date=UpdateAction.do_nothing(),
                due_date=UpdateAction.change_to(None),
                eisen=UpdateAction.do_nothing(),
                difficulty=UpdateAction.do_nothing(),
            )
        )

    await _associate(world, plan.ref_id, habit.ref_id)

    targets = [a.target.ref_id for a in await activities_of(world, plan)]
    assert task.ref_id not in targets
