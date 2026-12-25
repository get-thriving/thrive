"""Tests for the service that removes a habit stack."""

import pytest
from jupiter.core.apps.habits.sub.stack.root import HabitStack
from jupiter.core.apps.habits.sub.stack.service.remove import HabitStackRemoveService
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    habit_link,
    habit_stack_link,
    load_habit,
    plan_habit_stacks,
    what_else_hangs_off,
)
from jupiter.core.apps.time_plans.testing.builders import a_weekly_time_plan
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.storage.repository import EntityNotFoundError


async def _remove(world: World, stack: HabitStack) -> None:
    async with world.uow() as uow:
        await HabitStackRemoveService().remove(
            world.domain_context(), uow, NoOpProgressReporter(), stack.ref_id
        )


async def test_a_stack_is_removed_with_all_it_owns(world: World) -> None:
    """Its links, note and publishing."""
    stack = await a_habit_stack(world)
    await dress_up(world, habit_stack_link(stack), publish=True)

    await _remove(world, stack)

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(HabitStack).load_by_id(stack.ref_id, allow_archived=True)
    left = await what_hangs_off(world, habit_stack_link(stack))
    assert all(found == [] for found in left.values()), left


async def test_the_plans_let_go_of_it_and_its_habits_stay(world: World) -> None:
    """Its activities go; its habits, theirs, and their tasks stay."""
    habit = await a_habit(world)
    stack = await a_habit_stack(world, "Morning routine", habit)
    time_plan_ref_id = await a_weekly_time_plan(world)
    await plan_habit_stacks(world, time_plan_ref_id, stack)
    planned_habit = (await what_else_hangs_off(world, habit_link(habit)))[
        "time_plan_activities"
    ]

    await _remove(world, stack)

    left = await what_else_hangs_off(world, habit_stack_link(stack))
    assert left["time_plan_activities"] == []
    assert (await what_else_hangs_off(world, habit_link(habit)))[
        "time_plan_activities"
    ] == planned_habit
    stayed = await load_habit(world, habit)
    assert stayed.stack_ref_id is None
    assert (await what_hangs_off(world, habit_link(habit)))["inbox_tasks"] == [False]
