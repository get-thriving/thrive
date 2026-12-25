"""Tests for loading the time plan of a period, by a day in it."""

from jupiter.core.apps.time_plans.testing.builders import a_time_plan, time_plan_link
from jupiter.core.apps.time_plans.use_case.archive import (
    TimePlanArchiveArgs,
    TimePlanArchiveUseCase,
)
from jupiter.core.apps.time_plans.use_case.load_for_date_and_period import (
    TimePlanLoadForDateAndPeriodArgs,
    TimePlanLoadForDateAndPeriodResult,
    TimePlanLoadForTimeDateAndPeriodUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId

_WEEKLY = RecurringTaskPeriod.WEEKLY
_DAILY = RecurringTaskPeriod.DAILY


async def _load(
    world: World,
    day: str = "2026-06-17",
    period: RecurringTaskPeriod = _WEEKLY,
    *,
    allow_archived: bool = False,
    as_user: EntityId | None = None,
) -> TimePlanLoadForDateAndPeriodResult:
    return await world.execute(
        TimePlanLoadForTimeDateAndPeriodUseCase,
        TimePlanLoadForDateAndPeriodArgs(
            right_now=ADate.from_str(day),
            period=period,
            allow_archived=allow_archived,
        ),
        as_user=as_user,
    )


async def _archive(world: World, ref_id: EntityId) -> None:
    await world.execute(TimePlanArchiveUseCase, TimePlanArchiveArgs(ref_id=ref_id))


async def test_the_plan_of_the_period_is_found_with_the_ones_under_it(
    world: World,
) -> None:
    """Whatever day of the period is asked for; not those of other periods."""
    weekly = await a_time_plan(world, _WEEKLY, "2026-06-15")
    daily = await a_time_plan(world, _DAILY, "2026-06-18")
    await a_time_plan(world, _DAILY, "2026-06-23")
    await a_time_plan(world, RecurringTaskPeriod.MONTHLY, "2026-06-15")

    result = await _load(world)

    assert result.time_plan is not None
    assert result.time_plan.ref_id == weekly.ref_id
    assert [it.ref_id for it in result.sub_period_time_plans] == [daily.ref_id]


async def test_a_period_without_a_plan_has_none(world: World) -> None:
    """But still the ones under it."""
    daily = await a_time_plan(world, _DAILY, "2026-06-18")

    result = await _load(world)

    assert result.time_plan is None
    assert [it.ref_id for it in result.sub_period_time_plans] == [daily.ref_id]


async def test_archived_plans_are_found_when_asked(world: World) -> None:
    """A live plan of the period comes before an archived one."""
    archived = await a_time_plan(world, _WEEKLY, "2026-06-15")
    daily = await a_time_plan(world, _DAILY, "2026-06-18")
    await _archive(world, archived.ref_id)
    await _archive(world, daily.ref_id)

    hidden = await _load(world)
    shown = await _load(world, allow_archived=True)
    live = await a_time_plan(world, _WEEKLY, "2026-06-16")
    preferred = await _load(world, allow_archived=True)

    assert hidden.time_plan is None
    assert hidden.sub_period_time_plans == []
    assert shown.time_plan is not None
    assert shown.time_plan.ref_id == archived.ref_id
    assert [it.ref_id for it in shown.sub_period_time_plans] == [daily.ref_id]
    assert preferred.time_plan is not None
    assert preferred.time_plan.ref_id == live.ref_id


async def test_only_ones_own_plans_are_looked_at(world: World) -> None:
    """A plan shared with Bob lives in Ada's workspace, not his."""
    bob = await another_user(world)
    weekly = await a_time_plan(world)
    await invite(world, time_plan_link(weekly), bob)

    result = await _load(world, as_user=bob)

    assert result.time_plan is None
    assert result.sub_period_time_plans == []
