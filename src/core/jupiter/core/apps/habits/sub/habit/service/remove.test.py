"""Tests for the service that removes a habit."""

import pytest
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.habit.service.remove import HabitRemoveService
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    an_inactive_period,
    habit_link,
    inactive_periods_of,
    load_habit_stack,
    plan_habits,
    streak_marks_of,
    tasks_of,
    what_else_hangs_off,
)
from jupiter.core.apps.habits.testing.dressed_up import a_dressed_up_habit
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.time_plans.testing.builders import a_weekly_time_plan
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.storage.repository import EntityNotFoundError


async def _remove(world: World, habit: Habit) -> None:
    async with world.uow() as uow:
        await HabitRemoveService().remove(
            world.domain_context(), uow, NoOpProgressReporter(), habit.ref_id
        )


async def test_a_habit_is_removed_with_all_it_owns(world: World) -> None:
    """Its tasks, time blocks, links, note and publishing."""
    habit = await a_dressed_up_habit(world)

    await _remove(world, habit)

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(Habit).load_by_id(habit.ref_id, allow_archived=True)
    left = await what_hangs_off(world, habit_link(habit))
    assert all(found == [] for found in left.values()), left
    left_else = await what_else_hangs_off(world, habit_link(habit))
    assert all(found == [] for found in left_else.values()), left_else


async def test_its_streak_goes_with_it(world: World) -> None:
    """The marks of its days and the stretches that did not count."""
    habit = await a_habit(world)
    await an_inactive_period(
        world, habit, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-02")
    )
    assert await streak_marks_of(world, habit) != []

    await _remove(world, habit)

    assert await streak_marks_of(world, habit) == []
    assert await inactive_periods_of(world, habit) == []


async def test_the_time_plan_activities_for_it_and_its_tasks_go(
    world: World,
) -> None:
    """Nothing is left in a plan pointing at what is gone."""
    habit = await a_habit(world)
    time_plan_ref_id = await a_weekly_time_plan(world)
    await plan_habits(world, time_plan_ref_id, habit)
    async with world.uow() as uow:
        planned = await uow.get_for(TimePlanActivity).find_all(time_plan_ref_id)
    assert len(planned) == 2  # The habit, and its task for the week.

    await _remove(world, habit)

    async with world.uow() as uow:
        left = await uow.get_for(TimePlanActivity).find_all(
            time_plan_ref_id, allow_archived=True
        )
    assert left == []


async def test_an_archived_habit_is_removed_too(world: World) -> None:
    """With its archived tasks."""
    habit = await a_habit(world)
    async with world.uow() as uow:
        stored = await uow.get_for(Habit).load_by_id(habit.ref_id)
        await uow.get_for(Habit).save(
            stored.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    await _remove(world, habit)

    assert await tasks_of(world, habit) == []


async def test_its_stack_stays(world: World) -> None:
    """Only the habit goes from it."""
    habit = await a_habit(world)
    stack = await a_habit_stack(world, "Morning routine", habit)

    await _remove(world, habit)

    assert not (await load_habit_stack(world, stack)).archived
