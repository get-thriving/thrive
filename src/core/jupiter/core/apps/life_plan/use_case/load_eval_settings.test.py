"""Tests for loading how a life plan is evaluated."""

import pytest
from jupiter.core.apps.life_plan.eval_approach import LifePlanEvalApproach
from jupiter.core.apps.life_plan.testing.builders import change_eval_settings
from jupiter.core.apps.life_plan.use_case.load_eval_settings import (
    LifePlanLoadEvalSettingsArgs,
    LifePlanLoadEvalSettingsResult,
    LifePlanLoadEvalSettingsUseCase,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def _load(world: World) -> LifePlanLoadEvalSettingsResult:
    return await world.execute(
        LifePlanLoadEvalSettingsUseCase, LifePlanLoadEvalSettingsArgs()
    )


async def test_a_new_life_plan_is_not_evaluated(world: World) -> None:
    """And has no eval tasks."""
    result = await _load(world)

    assert result.eval_approach == LifePlanEvalApproach.NONE
    assert result.eval_periods == []
    assert result.eval_task_gen_params is None
    assert result.eval_task_scheduling_params == SchedulingParams.default()
    assert result.eval_task_generation_in_advance_days == {}
    assert result.eval_tasks == []


async def test_the_settings_come_with_the_eval_tasks(world: World) -> None:
    """As they were changed."""
    await change_eval_settings(
        world,
        eval_approach=LifePlanEvalApproach.TASK,
        eval_periods=[RecurringTaskPeriod.MONTHLY],
        eval_task_eisen=Eisen.IMPORTANT,
        eval_task_difficulty=Difficulty.EASY,
        eval_task_generation_in_advance_days={RecurringTaskPeriod.MONTHLY: 7},
    )

    result = await _load(world)

    assert result.eval_approach == LifePlanEvalApproach.TASK
    assert result.eval_periods == [RecurringTaskPeriod.MONTHLY]
    assert result.eval_task_gen_params is not None
    assert result.eval_task_gen_params.eisen == Eisen.IMPORTANT
    assert result.eval_task_generation_in_advance_days == {
        RecurringTaskPeriod.MONTHLY: 7
    }
    assert len(result.eval_tasks) == 1


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _load(world)
