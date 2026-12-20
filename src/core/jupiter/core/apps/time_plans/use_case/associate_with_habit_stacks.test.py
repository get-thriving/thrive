"""Tests for putting habit stacks in a time plan."""

import pytest
from jupiter.core.apps.habits.sub.habit.use_case.suspend import (
    HabitSuspendArgs,
    HabitSuspendUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    habit_link,
    habit_stack_link,
)
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.testing.builders import (
    a_time_plan,
    activities_of,
    time_plan_link,
)
from jupiter.core.apps.time_plans.use_case.associate_with_habit_stacks import (
    TimePlanAssociateWithHabitStacksArgs,
    TimePlanAssociateWithHabitStacksResult,
    TimePlanAssociateWithHabitStacksUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError

_DAILY = RecurringTaskPeriod.DAILY


async def _associate(
    world: World,
    time_plan_ref_id: EntityId,
    *habit_stack_ref_ids: EntityId,
    as_user: EntityId | None = None,
) -> TimePlanAssociateWithHabitStacksResult:
    return await world.execute(
        TimePlanAssociateWithHabitStacksUseCase,
        TimePlanAssociateWithHabitStacksArgs(
            ref_id=time_plan_ref_id,
            habit_stack_ref_ids=list(habit_stack_ref_ids),
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
        as_user=as_user,
    )


async def test_a_stack_comes_with_its_habits_and_their_tasks(world: World) -> None:
    """All but the suspended ones; planned again it is no change."""
    plan = await a_time_plan(world)
    stretch = await a_habit(world, "Stretch", period=_DAILY)
    read = await a_habit(world, "Read", period=_DAILY)
    resting = await a_habit(world, "Resting", period=_DAILY)
    stack = await a_habit_stack(
        world, "Morning routine", stretch, read, resting, period=_DAILY
    )
    await world.execute(HabitSuspendUseCase, HabitSuspendArgs(ref_id=resting.ref_id))

    result = await _associate(world, plan.ref_id, stack.ref_id)
    again = await _associate(world, plan.ref_id, stack.ref_id)

    assert result.new_time_plan_activities[0].target == habit_stack_link(stack)
    activities = await activities_of(world, plan)
    assert {a.target for a in activities if a.is_target_habit} == {
        habit_link(stretch),
        habit_link(read),
    }
    assert len([a for a in activities if a.is_target_inbox_task]) == 14
    assert again.new_time_plan_activities == []


async def test_what_cannot_be_planned_is_refused(world: World) -> None:
    """No stacks, or a plan too long for them."""
    plan = await a_time_plan(world)
    monthly = await a_time_plan(world, RecurringTaskPeriod.MONTHLY)
    stack = await a_habit_stack(world)

    with pytest.raises(InputValidationError, match="You must specify"):
        await _associate(world, plan.ref_id)
    with pytest.raises(InputValidationError, match="daily or weekly"):
        await _associate(world, monthly.ref_id, stack.ref_id)


async def test_a_stack_one_never_saw_is_refused(world: World) -> None:
    """As is a plan one only reads."""
    bob = await another_user(world)
    bobs_plan = await a_time_plan(world, as_user=bob)
    adas_plan = await a_time_plan(world)
    await invite(world, time_plan_link(adas_plan), bob)
    private = await a_habit_stack(world, "Private")
    bobs = await a_habit_stack(world, "Bob's", as_user=bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(world, bobs_plan.ref_id, private.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(world, adas_plan.ref_id, bobs.ref_id, as_user=bob)

    assert await activities_of(world, bobs_plan) == []
