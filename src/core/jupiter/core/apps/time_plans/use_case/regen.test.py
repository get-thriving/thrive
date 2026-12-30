"""Tests for generating the time plans of today again."""

import pytest
from jupiter.core.apps.time_plans.domain import TimePlanDomain
from jupiter.core.apps.time_plans.testing.builders import (
    a_generated_time_plan,
    planning_tasks_of,
    time_plans_of,
)
from jupiter.core.apps.time_plans.use_case.regen import (
    TimePlanRegenArgs,
    TimePlanRegenUseCase,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.base.adate import ADate
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError


async def test_the_plans_of_today_are_generated(world: World) -> None:
    """Each period of the settings gets its plan."""
    await world.execute(TimePlanRegenUseCase, TimePlanRegenArgs())

    assert {plan.period for plan in await time_plans_of(world)} == {
        RecurringTaskPeriod.WEEKLY,
        RecurringTaskPeriod.QUARTERLY,
    }


async def test_what_was_generated_follows_the_settings_again(world: World) -> None:
    """The planning task takes the new difficulty, and no plan is doubled."""
    plan = await a_generated_time_plan(world)
    async with world.uow() as uow:
        domain = await uow.get_for(TimePlanDomain).load_by_parent(
            world.workspace_ref_id
        )
        await uow.get_for(TimePlanDomain).save(
            domain.update(
                world.domain_context(),
                periods=UpdateAction.do_nothing(),
                generation_approach=UpdateAction.do_nothing(),
                generation_in_advance_days=UpdateAction.do_nothing(),
                planning_task_eisen=UpdateAction.do_nothing(),
                planning_task_difficulty=UpdateAction.change_to(Difficulty.HARD),
                planning_task_scheduling_params=UpdateAction.do_nothing(),
                include_aspects_in_note=UpdateAction.do_nothing(),
                include_goals_in_note=UpdateAction.do_nothing(),
            )
        )

    await world.execute(TimePlanRegenUseCase, TimePlanRegenArgs())

    [task] = await planning_tasks_of(world, plan)
    assert task.difficulty == Difficulty.HARD
    weekly = [
        p for p in await time_plans_of(world) if p.period == RecurringTaskPeriod.WEEKLY
    ]
    assert [p.ref_id for p in weekly] == [plan.ref_id]


async def test_time_plans_must_be_on(world: World) -> None:
    """To generate them."""
    await world.set_workspace_feature(WorkspaceFeature.TIME_PLANS, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(TimePlanRegenUseCase, TimePlanRegenArgs())


async def test_the_plans_go_by_the_day_of_the_user(world: World) -> None:
    """Three days on from the 30th of June, not from the 1st of July of UTC."""
    await spend_the_evening_in_new_york(world)

    await world.execute(TimePlanRegenUseCase, TimePlanRegenArgs())

    [weekly] = [
        plan
        for plan in await time_plans_of(world)
        if plan.period == RecurringTaskPeriod.WEEKLY
    ]
    assert weekly.right_now == ADate.from_str("2026-07-03")
