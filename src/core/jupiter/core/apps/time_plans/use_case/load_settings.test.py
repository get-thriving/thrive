"""Tests for loading the time plan settings of a workspace."""

import pytest
from jupiter.core.apps.time_plans.generation_approach import TimePlanGenerationApproach
from jupiter.core.apps.time_plans.testing.builders import (
    a_generated_time_plan,
    time_plan_link,
)
from jupiter.core.apps.time_plans.use_case.load_settings import (
    TimePlanLoadSettingsArgs,
    TimePlanLoadSettingsUseCase,
)
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_the_settings_of_a_new_workspace(world: World) -> None:
    """Weekly and quarterly plans and their planning tasks, with nothing planned yet."""
    result = await world.execute(
        TimePlanLoadSettingsUseCase, TimePlanLoadSettingsArgs()
    )

    assert set(result.periods) == {
        RecurringTaskPeriod.WEEKLY,
        RecurringTaskPeriod.QUARTERLY,
    }
    assert result.generation_approach == TimePlanGenerationApproach.BOTH_PLAN_AND_TASK
    assert result.generation_in_advance_days == {
        RecurringTaskPeriod.WEEKLY: 3,
        RecurringTaskPeriod.QUARTERLY: 14,
    }
    assert result.planning_task_gen_params is not None
    assert result.planning_task_gen_params.eisen == Eisen.IMPORTANT
    assert result.planning_task_scheduling_params.is_schedulable
    assert not result.include_aspects_in_note
    assert not result.include_goals_in_note
    assert result.planning_tasks == []


async def test_the_planning_tasks_of_the_workspace_come_along(world: World) -> None:
    """Only those of the one asking."""
    bob = await another_user(world)
    plan = await a_generated_time_plan(world)
    await a_generated_time_plan(world, as_user=bob)

    result = await world.execute(
        TimePlanLoadSettingsUseCase, TimePlanLoadSettingsArgs()
    )

    assert [task.owner for task in result.planning_tasks] == [time_plan_link(plan)]


async def test_time_plans_must_be_on(world: World) -> None:
    """To see their settings."""
    await world.set_workspace_feature(WorkspaceFeature.TIME_PLANS, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(TimePlanLoadSettingsUseCase, TimePlanLoadSettingsArgs())
