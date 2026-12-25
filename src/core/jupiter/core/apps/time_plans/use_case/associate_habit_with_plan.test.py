"""Tests for putting a habit in some time plans."""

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
from jupiter.core.apps.time_plans.use_case.associate_habit_with_plan import (
    TimePlanAssociateHabitWithPlanArgs,
    TimePlanAssociateHabitWithPlanResult,
    TimePlanAssociateHabitWithPlanUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


async def _associate(
    world: World,
    habit_ref_id: EntityId,
    *time_plan_ref_ids: EntityId,
    as_user: EntityId | None = None,
) -> TimePlanAssociateHabitWithPlanResult:
    return await world.execute(
        TimePlanAssociateHabitWithPlanUseCase,
        TimePlanAssociateHabitWithPlanArgs(
            habit_ref_id=habit_ref_id,
            time_plan_ref_ids=list(time_plan_ref_ids),
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
        as_user=as_user,
    )


async def test_a_habit_goes_in_each_plan_with_its_tasks(world: World) -> None:
    """Those in each plan's days, made as needed."""
    this_week = await a_time_plan(world)
    next_week = await a_time_plan(world, RecurringTaskPeriod.WEEKLY, "2026-06-22")
    habit = await a_habit(world, "Stretch", period=RecurringTaskPeriod.DAILY)

    await _associate(world, habit.ref_id, this_week.ref_id, next_week.ref_id)
    again = await _associate(world, habit.ref_id, this_week.ref_id)

    for plan in (this_week, next_week):
        activities = await activities_of(world, plan)
        assert [a.target for a in activities if a.is_target_habit] == [
            habit_link(habit)
        ]
        assert len([a for a in activities if a.is_target_inbox_task]) == 7
    assert again.new_time_plan_activities == []


async def test_what_cannot_be_planned_is_refused(world: World) -> None:
    """No plans, a plan too long for habits, or a suspended habit."""
    monthly = await a_time_plan(world, RecurringTaskPeriod.MONTHLY)
    plan = await a_time_plan(world)
    habit = await a_habit(world)
    suspended = await a_habit(world, "Suspended")
    await world.execute(HabitSuspendUseCase, HabitSuspendArgs(ref_id=suspended.ref_id))

    with pytest.raises(InputValidationError, match="You must specify"):
        await _associate(world, habit.ref_id)
    with pytest.raises(InputValidationError, match="does not allow habit"):
        await _associate(world, habit.ref_id, monthly.ref_id)
    with pytest.raises(InputValidationError, match="Suspended habits"):
        await _associate(world, suspended.ref_id, plan.ref_id)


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

    result = await _associate(world, shared.ref_id, bobs_plan.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(world, private.ref_id, bobs_plan.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(world, shared.ref_id, adas_plan.ref_id, as_user=bob)

    assert result.new_time_plan_activities[0].target == habit_link(shared)
