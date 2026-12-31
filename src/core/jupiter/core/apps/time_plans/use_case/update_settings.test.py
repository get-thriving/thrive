"""Tests for changing the time plan settings of a workspace."""

import pytest
from jupiter.core.apps.time_plans.generation_approach import TimePlanGenerationApproach
from jupiter.core.apps.time_plans.source import TimePlanSource
from jupiter.core.apps.time_plans.testing.builders import (
    a_generated_time_plan,
    a_time_plan,
    change_settings,
    planning_tasks_of,
    the_time_plan_domain,
    time_plans_of,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import Schedulability
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError

_WEEKLY = RecurringTaskPeriod.WEEKLY
_MONTHLY = RecurringTaskPeriod.MONTHLY
_QUARTERLY = RecurringTaskPeriod.QUARTERLY


async def test_turning_generation_off_archives_what_it_made(world: World) -> None:
    """The generated plans and their planning tasks, not the ones made by hand."""
    generated = await a_generated_time_plan(world)
    written = await a_time_plan(world, _MONTHLY)

    await change_settings(
        world,
        generation_approach=TimePlanGenerationApproach.NONE,
        generation_in_advance_days={},
        planning_task_eisen=None,
        planning_task_difficulty=None,
    )

    plans = {it.ref_id: it for it in await time_plans_of(world)}
    assert plans[generated.ref_id].archived
    assert not plans[written.ref_id].archived
    assert [it.archived for it in await planning_tasks_of(world, generated)] == [True]
    domain = await the_time_plan_domain(world)
    assert domain.generation_approach == TimePlanGenerationApproach.NONE
    assert domain.planning_task_gen_params is None


async def test_keeping_only_plans_archives_the_planning_tasks(world: World) -> None:
    """The plans stay."""
    generated = await a_generated_time_plan(world)

    await change_settings(
        world,
        generation_approach=TimePlanGenerationApproach.ONLY_PLAN,
        planning_task_eisen=None,
        planning_task_difficulty=None,
    )

    assert not (await time_plans_of(world))[0].archived
    assert [it.archived for it in await planning_tasks_of(world, generated)] == [True]


async def test_dropping_a_period_archives_its_generated_plans(world: World) -> None:
    """Those of the other periods stay."""
    weekly = await a_generated_time_plan(world)
    quarterly = await a_generated_time_plan(world, _QUARTERLY)

    await change_settings(
        world, periods=[_QUARTERLY], generation_in_advance_days={_QUARTERLY: 14}
    )

    plans = {it.ref_id: it for it in await time_plans_of(world)}
    assert plans[weekly.ref_id].archived
    assert not plans[quarterly.ref_id].archived
    assert (await the_time_plan_domain(world)).periods == {_QUARTERLY}


async def test_adding_a_period_generates_its_plan(world: World) -> None:
    """Right away, for today."""
    await change_settings(
        world,
        periods=[_WEEKLY, _MONTHLY, _QUARTERLY],
        generation_in_advance_days={_WEEKLY: 3, _MONTHLY: 7, _QUARTERLY: 14},
    )

    generated = [
        plan
        for plan in await time_plans_of(world)
        if plan.source == TimePlanSource.GENERATED and not plan.archived
    ]
    assert {plan.period for plan in generated} == {_WEEKLY, _MONTHLY, _QUARTERLY}
    for plan in generated:
        assert len(await planning_tasks_of(world, plan)) == 1


async def test_the_rest_of_the_settings_are_kept(world: World) -> None:
    """The planning task's eisen, difficulty and scheduling, and the note's sections."""
    await change_settings(
        world,
        planning_task_eisen=Eisen.REGULAR,
        planning_task_difficulty=Difficulty.HARD,
        include_aspects_in_note=True,
        include_goals_in_note=True,
        schedulability=Schedulability.SCHEDULABLE,
        scheduling_event_duration_mins=45,
        scheduling_event_count=2,
    )

    domain = await the_time_plan_domain(world)
    assert domain.planning_task_gen_params is not None
    assert domain.planning_task_gen_params.eisen == Eisen.REGULAR
    assert domain.planning_task_gen_params.difficulty == Difficulty.HARD
    assert domain.include_aspects_in_note
    assert domain.include_goals_in_note
    assert domain.planning_task_scheduling_params.event_duration_mins == 45
    assert domain.planning_task_scheduling_params.event_count == 2


async def test_inconsistent_settings_are_refused(world: World) -> None:
    """Days in advance without generation, or a period without its days."""
    with pytest.raises(InputValidationError, match="cannot be set if generation"):
        await change_settings(
            world,
            generation_approach=TimePlanGenerationApproach.NONE,
            planning_task_eisen=None,
            planning_task_difficulty=None,
        )
    with pytest.raises(InputValidationError, match="Each period needs its days"):
        await change_settings(world, periods=[_WEEKLY, _MONTHLY])

    assert (await the_time_plan_domain(world)).periods == {_WEEKLY, _QUARTERLY}


async def test_time_plans_must_be_on(world: World) -> None:
    """To change their settings."""
    await world.set_workspace_feature(WorkspaceFeature.TIME_PLANS, False)

    with pytest.raises(UnavailableForContextError):
        await change_settings(world, include_aspects_in_note=True)


async def test_what_is_archived_goes_by_the_day_of_the_user(world: World) -> None:
    """June's plan is still this month's in New York, though not in UTC."""
    await change_settings(
        world, periods=[_MONTHLY], generation_in_advance_days={_MONTHLY: 3}
    )
    await spend_the_evening_in_new_york(world)

    await change_settings(
        world,
        generation_approach=TimePlanGenerationApproach.NONE,
        generation_in_advance_days={},
        planning_task_eisen=None,
        planning_task_difficulty=None,
    )

    [plan] = await time_plans_of(world)
    assert plan.archived
