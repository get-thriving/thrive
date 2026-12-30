"""Tests for regenerating the eval tasks of a life plan."""

import dataclasses

import pytest
from jupiter.core.apps.life_plan.eval_approach import LifePlanEvalApproach
from jupiter.core.apps.life_plan.root import LifePlan
from jupiter.core.apps.life_plan.testing.builders import (
    change_eval_settings,
    eval_tasks_of,
    the_life_plan,
)
from jupiter.core.apps.life_plan.use_case.regen import (
    LifePlanRegenArgs,
    LifePlanRegenUseCase,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import NEW_YORK, move_to
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.use_case import UnavailableForContextError


async def _regen(world: World) -> None:
    await world.execute(LifePlanRegenUseCase, LifePlanRegenArgs())


async def test_the_eval_tasks_are_brought_back_in_line(world: World) -> None:
    """With the settings as they are now, once each."""
    await change_eval_settings(
        world,
        eval_approach=LifePlanEvalApproach.TASK,
        eval_periods=[RecurringTaskPeriod.MONTHLY],
        eval_task_eisen=Eisen.IMPORTANT,
        eval_task_difficulty=Difficulty.HARD,
        eval_task_generation_in_advance_days={RecurringTaskPeriod.MONTHLY: 7},
    )
    [task] = await eval_tasks_of(world)
    async with world.uow() as uow:
        await uow.get_for(InboxTask).save(
            dataclasses.replace(task, eisen=Eisen.REGULAR)
        )

    await _regen(world)
    await _regen(world)

    [regenerated] = await eval_tasks_of(world)
    assert regenerated.ref_id == task.ref_id
    assert regenerated.eisen == Eisen.IMPORTANT


async def test_without_eval_nothing_is_made(world: World) -> None:
    """Even with periods left behind."""
    life_plan = await the_life_plan(world)
    async with world.uow() as uow:
        await uow.get_for(LifePlan).save(
            dataclasses.replace(life_plan, eval_periods={RecurringTaskPeriod.MONTHLY})
        )

    await _regen(world)

    assert await eval_tasks_of(world) == []


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _regen(world)


async def test_the_eval_tasks_go_by_the_day_of_the_user(world: World) -> None:
    """Seven days on it is still June in New York, so none is made for July."""
    await change_eval_settings(
        world,
        eval_approach=LifePlanEvalApproach.TASK,
        eval_periods=[RecurringTaskPeriod.MONTHLY],
        eval_task_eisen=Eisen.IMPORTANT,
        eval_task_difficulty=Difficulty.HARD,
        eval_task_generation_in_advance_days={RecurringTaskPeriod.MONTHLY: 7},
    )
    await move_to(world, NEW_YORK)
    # The 23rd in New York and the 24th in UTC, seven days on from which is July.
    world.time.set(Timestamp.from_components(2026, 6, 24, 1, 0))

    await _regen(world)

    [task] = await eval_tasks_of(world)
    assert task.due_date == ADate.from_str("2026-06-30")
