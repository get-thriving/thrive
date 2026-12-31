"""Tests for putting big plans in a time plan."""

import pytest
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.testing.builders import a_big_plan, big_plan_link
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.testing.builders import (
    a_time_plan,
    activities_of,
    plan_big_plans,
    time_plan_link,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


async def _big_plan(world: World, ref_id: EntityId) -> BigPlan:
    async with world.uow() as uow:
        return await uow.get_for(BigPlan).load_by_id(ref_id)


async def test_big_plans_are_planned_with_the_dates_of_the_plan(world: World) -> None:
    """Even in a plan as long as a quarter."""
    quarter = await a_time_plan(world, RecurringTaskPeriod.QUARTERLY)
    big_plan = await a_big_plan(world)

    [activity] = await plan_big_plans(world, quarter, big_plan.ref_id)

    assert activity.is_target_big_plan
    assert activity.kind == TimePlanActivityKind.MAKE_PROGRESS
    stored = await _big_plan(world, big_plan.ref_id)
    assert stored.actionable_date == ADate.from_str("2026-04-01")
    assert stored.due_date == ADate.from_str("2026-06-30")


async def test_dates_are_kept_unless_asked_to_override_them(world: World) -> None:
    """A later plan moves them only when told to."""
    plan = await a_time_plan(world)
    later = await a_time_plan(world, RecurringTaskPeriod.WEEKLY, "2026-06-22")
    other_later = await a_time_plan(world, RecurringTaskPeriod.DAILY, "2026-06-23")
    big_plan = await a_big_plan(world)
    await plan_big_plans(world, plan, big_plan.ref_id)

    await plan_big_plans(world, later, big_plan.ref_id)
    kept = await _big_plan(world, big_plan.ref_id)
    await plan_big_plans(
        world, other_later, big_plan.ref_id, override_existing_dates=True
    )
    moved = await _big_plan(world, big_plan.ref_id)

    assert kept.due_date == ADate.from_str("2026-06-21")
    assert moved.actionable_date == ADate.from_str("2026-06-23")
    assert moved.due_date == ADate.from_str("2026-06-23")


async def test_no_big_plans_is_refused(world: World) -> None:
    """There must be something to plan."""
    plan = await a_time_plan(world)

    with pytest.raises(InputValidationError, match="You must specifiy"):
        await plan_big_plans(world, plan)


async def test_a_big_plan_one_only_reads_keeps_its_dates(world: World) -> None:
    """One never seen is refused."""
    bob = await another_user(world)
    plan = await a_time_plan(world, as_user=bob)
    shared = await a_big_plan(world, "Shared")
    written = await a_big_plan(world, "Written")
    private = await a_big_plan(world, "Private")
    await invite(world, big_plan_link(shared), bob)
    await invite(world, big_plan_link(written), bob, level=AccessLevel.WRITER)

    await plan_big_plans(world, plan, shared.ref_id, written.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await plan_big_plans(world, plan, private.ref_id, as_user=bob)

    assert (await _big_plan(world, shared.ref_id)).due_date is None
    assert (await _big_plan(world, written.ref_id)).due_date == ADate.from_str(
        "2026-06-21"
    )
    assert len(await activities_of(world, plan)) == 2


async def test_a_plan_one_only_reads_takes_nothing(world: World) -> None:
    """Planning is writing to it."""
    bob = await another_user(world)
    plan = await a_time_plan(world)
    await invite(world, time_plan_link(plan), bob)
    bobs = await a_big_plan(world, "Bob's", as_user=bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await plan_big_plans(world, plan, bobs.ref_id, as_user=bob)
