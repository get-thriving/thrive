"""Tests for generating what time plans need, for a day."""

import pytest
from jupiter.core.apps.time_plans.source import TimePlanSource
from jupiter.core.apps.time_plans.testing.builders import (
    planning_tasks_of,
    time_plans_of,
)
from jupiter.core.apps.time_plans.use_case.gen_for_time_plan import (
    TimePlanGenForTimePlanArgs,
    TimePlanGenForTimePlanUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.use_case import UnavailableForContextError


async def _gen(world: World, day: str, *periods: RecurringTaskPeriod) -> None:
    await world.execute(
        TimePlanGenForTimePlanUseCase,
        TimePlanGenForTimePlanArgs(
            right_now=ADate.from_str(day), period=list(periods) or None
        ),
    )


async def test_the_plans_of_the_day_are_generated(world: World) -> None:
    """For each period of the settings, with a planning task each."""
    await _gen(world, "2026-06-15")

    plans = await time_plans_of(world)
    assert {plan.period for plan in plans} == {
        RecurringTaskPeriod.WEEKLY,
        RecurringTaskPeriod.QUARTERLY,
    }
    assert all(plan.source == TimePlanSource.GENERATED for plan in plans)
    for plan in plans:
        assert len(await planning_tasks_of(world, plan)) == 1


async def test_only_the_periods_asked_for_are_generated(world: World) -> None:
    """And again for the same day changes nothing."""
    await _gen(world, "2026-06-15", RecurringTaskPeriod.WEEKLY)
    await _gen(world, "2026-06-16", RecurringTaskPeriod.WEEKLY)

    [plan] = await time_plans_of(world)
    assert plan.period == RecurringTaskPeriod.WEEKLY
    assert plan.start_date == ADate.from_str("2026-06-15")


async def test_time_plans_must_be_on(world: World) -> None:
    """To generate them."""
    await world.set_workspace_feature(WorkspaceFeature.TIME_PLANS, False)

    with pytest.raises(UnavailableForContextError):
        await _gen(world, "2026-06-15")
