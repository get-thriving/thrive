"""Tests for putting a big plan in some time plans."""

import pytest
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.testing.builders import a_big_plan, big_plan_link
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.testing.builders import a_time_plan, time_plan_link
from jupiter.core.apps.time_plans.use_case.associate_big_plan_with_plan import (
    TimePlanAssociateBigPlanWithPlanArgs,
    TimePlanAssociateBigPlanWithPlanResult,
    TimePlanAssociateBigPlanWithPlanUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


async def _associate(
    world: World,
    big_plan_ref_id: EntityId,
    *time_plan_ref_ids: EntityId,
    as_user: EntityId | None = None,
) -> TimePlanAssociateBigPlanWithPlanResult:
    return await world.execute(
        TimePlanAssociateBigPlanWithPlanUseCase,
        TimePlanAssociateBigPlanWithPlanArgs(
            big_plan_ref_id=big_plan_ref_id,
            time_plan_ref_ids=list(time_plan_ref_ids),
            kind=TimePlanActivityKind.MAKE_PROGRESS,
            feasability=TimePlanActivityFeasability.MUST_DO,
        ),
        as_user=as_user,
    )


async def _big_plan(world: World, ref_id: EntityId) -> BigPlan:
    async with world.uow() as uow:
        return await uow.get_for(BigPlan).load_by_id(ref_id)


async def test_a_big_plan_goes_in_each_plan_with_the_dates_of_the_last(
    world: World,
) -> None:
    """Planned again in a plan it is in already is no change."""
    week = await a_time_plan(world)
    month = await a_time_plan(world, RecurringTaskPeriod.MONTHLY, "2026-07-01")
    big_plan = await a_big_plan(world)

    result = await _associate(world, big_plan.ref_id, week.ref_id, month.ref_id)
    again = await _associate(world, big_plan.ref_id, week.ref_id)

    assert {a.time_plan.ref_id for a in result.new_time_plan_activities} == {
        week.ref_id,
        month.ref_id,
    }
    assert again.new_time_plan_activities == []
    stored = await _big_plan(world, big_plan.ref_id)
    assert stored.actionable_date == ADate.from_str("2026-07-01")
    assert stored.due_date == ADate.from_str("2026-07-31")


async def test_no_plans_is_refused(world: World) -> None:
    """There must be somewhere to plan it."""
    big_plan = await a_big_plan(world)

    with pytest.raises(InputValidationError, match="You must specify"):
        await _associate(world, big_plan.ref_id)


async def test_a_big_plan_one_only_reads_keeps_its_dates(world: World) -> None:
    """One never seen is refused, as is a plan one only reads."""
    bob = await another_user(world)
    bobs_plan = await a_time_plan(world, as_user=bob)
    adas_plan = await a_time_plan(world)
    await invite(world, time_plan_link(adas_plan), bob)
    shared = await a_big_plan(world, "Shared")
    private = await a_big_plan(world, "Private")
    await invite(world, big_plan_link(shared), bob)

    await _associate(world, shared.ref_id, bobs_plan.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(world, private.ref_id, bobs_plan.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _associate(world, shared.ref_id, adas_plan.ref_id, as_user=bob)

    assert (await _big_plan(world, shared.ref_id)).due_date is None
