"""Builders for time plans, in a `World`."""

from jupiter.core.apps.time_plans.use_case.create import (
    TimePlanCreateArgs,
    TimePlanCreateUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def a_weekly_time_plan(
    world: World, *, as_user: EntityId | None = None
) -> EntityId:
    """A new weekly time plan, for the week of the tests' day, and its id."""
    result = await world.execute(
        TimePlanCreateUseCase,
        TimePlanCreateArgs(
            right_now=world.time.get_current_date(),
            period=RecurringTaskPeriod.WEEKLY,
        ),
        as_user=as_user,
    )
    return result.new_time_plan.ref_id
