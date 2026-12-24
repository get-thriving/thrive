"""Tests for putting chore stacks in a time plan."""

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
from jupiter.core.apps.time_plans.use_case.associate_with_chore_stacks import (
    TimePlanAssociateWithChoreStacksArgs,
    TimePlanAssociateWithChoreStacksResult,
    TimePlanAssociateWithChoreStacksUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.testing.builders import store_chore_task
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError

_DAILY = RecurringTaskPeriod.DAILY


async def _associate(
    world: World,
    time_plan_ref_id: EntityId,
    *chore_stack_ref_ids: EntityId,
    as_user: EntityId | None = None,
) -> TimePlanAssociateWithChoreStacksResult:
    return await world.execute(
        TimePlanAssociateWithChoreStacksUseCase,
        TimePlanAssociateWithChoreStacksArgs(
            ref_id=time_plan_ref_id,
            chore_stack_ref_ids=list(chore_stack_ref_ids),
            kind=TimePlanActivityKind.FINISH,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
        as_user=as_user,
    )


async def test_a_stack_comes_with_its_chores_and_their_tasks(world: World) -> None:
    """All but the suspended ones; planned again it is no change."""
    plan = await a_time_plan(world)
    stretch = await a_chore(world, "Tidy up", period=_DAILY)
    read = await a_chore(world, "Dust", period=_DAILY)
    resting = await a_chore(world, "Resting", period=_DAILY)
    stack = await a_chore_stack(
        world, "Saturday cleaning", stretch, read, resting, period=_DAILY
    )
    await world.execute(ChoreSuspendUseCase, ChoreSuspendArgs(ref_id=resting.ref_id))

    result = await _associate(world, plan.ref_id, stack.ref_id)
    again = await _associate(world, plan.ref_id, stack.ref_id)

    assert result.new_time_plan_activities[0].target == chore_stack_link(stack)
    activities = await activities_of(world, plan)
    assert {a.target for a in activities if a.is_target_chore} == {
        chore_link(stretch),
        chore_link(read),
    }
    assert len([a for a in activities if a.is_target_inbox_task]) == 14
    assert again.new_time_plan_activities == []


async def test_what_cannot_be_planned_is_refused(world: World) -> None:
    """No stacks, or a plan too long for them."""
    plan = await a_time_plan(world)
    monthly = await a_time_plan(world, RecurringTaskPeriod.MONTHLY)
    stack = await a_chore_stack(world)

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
    private = await a_chore_stack(world, "Private")
    bobs = await a_chore_stack(world, "Bob's", as_user=bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(world, bobs_plan.ref_id, private.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(world, adas_plan.ref_id, bobs.ref_id, as_user=bob)

    assert await activities_of(world, bobs_plan) == []


async def test_a_task_outside_the_plan_is_left_out_of_it(world: World) -> None:
    """Due after the week of the plan."""
    plan = await a_time_plan(world)
    chore = await a_chore(world)
    stack = await a_chore_stack(world, "Saturday cleaning", chore)
    later = await store_chore_task(
        world, chore.ref_id, at=world.time.get_current_time()
    )

    await _associate(world, plan.ref_id, stack.ref_id)

    targets = [a.target.ref_id for a in await activities_of(world, plan)]
    assert later.ref_id not in targets


async def test_a_stack_with_no_chores_is_planned_alone(world: World) -> None:
    """There is nothing of it to make tasks for."""
    plan = await a_time_plan(world)
    stack = await a_chore_stack(world, "Saturday cleaning")

    await _associate(world, plan.ref_id, stack.ref_id)

    assert [a.target for a in await activities_of(world, plan)] == [
        chore_stack_link(stack)
    ]
