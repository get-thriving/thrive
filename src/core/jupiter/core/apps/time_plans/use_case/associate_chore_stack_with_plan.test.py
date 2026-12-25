"""Tests for putting a chore stack in some time plans."""

import pytest
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    chore_link,
    chore_stack_link,
)
from jupiter.core.apps.chores.use_case.suspend import (
    ChoreSuspendArgs,
    ChoreSuspendUseCase,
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
from jupiter.core.apps.time_plans.use_case.associate_chore_stack_with_plan import (
    TimePlanAssociateChoreStackWithPlanArgs,
    TimePlanAssociateChoreStackWithPlanResult,
    TimePlanAssociateChoreStackWithPlanUseCase,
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
    chore_stack_ref_id: EntityId,
    *time_plan_ref_ids: EntityId,
    as_user: EntityId | None = None,
) -> TimePlanAssociateChoreStackWithPlanResult:
    return await world.execute(
        TimePlanAssociateChoreStackWithPlanUseCase,
        TimePlanAssociateChoreStackWithPlanArgs(
            chore_stack_ref_id=chore_stack_ref_id,
            time_plan_ref_ids=list(time_plan_ref_ids),
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
        as_user=as_user,
    )


async def test_a_stack_goes_in_each_plan_with_its_chores_and_tasks(
    world: World,
) -> None:
    """All but the suspended chores; planned again it is no change."""
    this_week = await a_time_plan(world)
    next_week = await a_time_plan(world, RecurringTaskPeriod.WEEKLY, "2026-06-22")
    stretch = await a_chore(world, "Tidy up", period=_DAILY)
    resting = await a_chore(world, "Resting", period=_DAILY)
    stack = await a_chore_stack(
        world, "Saturday cleaning", stretch, resting, period=_DAILY
    )
    await world.execute(ChoreSuspendUseCase, ChoreSuspendArgs(ref_id=resting.ref_id))

    await _associate(world, stack.ref_id, this_week.ref_id, next_week.ref_id)
    again = await _associate(world, stack.ref_id, this_week.ref_id)

    for plan in (this_week, next_week):
        activities = await activities_of(world, plan)
        assert {a.target for a in activities if not a.is_target_inbox_task} == {
            chore_stack_link(stack),
            chore_link(stretch),
        }
        assert len([a for a in activities if a.is_target_inbox_task]) == 7
    assert again.new_time_plan_activities == []



async def test_a_stack_without_chores_goes_in_alone(world: World) -> None:
    """There is nothing to make tasks of."""
    plan = await a_time_plan(world)
    stack = await a_chore_stack(world, "Empty")

    await _associate(world, stack.ref_id, plan.ref_id)

    assert [a.target for a in await activities_of(world, plan)] == [
        chore_stack_link(stack)
    ]

async def test_what_cannot_be_planned_is_refused(world: World) -> None:
    """No plans, or a plan too long for stacks."""
    monthly = await a_time_plan(world, RecurringTaskPeriod.MONTHLY)
    stack = await a_chore_stack(world)

    with pytest.raises(InputValidationError, match="You must specify"):
        await _associate(world, stack.ref_id)
    with pytest.raises(InputValidationError, match="does not allow"):
        await _associate(world, stack.ref_id, monthly.ref_id)


async def test_a_stack_one_never_saw_is_refused(world: World) -> None:
    """As is a plan one only reads."""
    bob = await another_user(world)
    bobs_plan = await a_time_plan(world, as_user=bob)
    adas_plan = await a_time_plan(world)
    await invite(world, time_plan_link(adas_plan), bob)
    private = await a_chore_stack(world, "Private")
    bobs = await a_chore_stack(world, "Bob's", as_user=bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(world, private.ref_id, bobs_plan.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(world, bobs.ref_id, adas_plan.ref_id, as_user=bob)
