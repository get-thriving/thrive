"""Tests for the service that sets the habits of a stack."""

from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.stack.root import HabitStack
from jupiter.core.apps.habits.sub.stack.service.assign_habits import (
    HabitStackAssignHabitsService,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    load_habit,
)
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _assign(world: World, stack: HabitStack, *habits: Habit) -> list[Habit]:
    async with world.uow() as uow:
        return await HabitStackAssignHabitsService().do_it(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            stack,
            [await load_habit(world, habit) for habit in habits],
        )


async def test_the_stack_gets_exactly_the_habits_given(world: World) -> None:
    """Those not given leave it, the new ones join, the others are left alone."""
    leaving = await a_habit(world, "Dust the shelves")
    staying = await a_habit(world, "Read a book")
    joining = await a_habit(world, "Take out the bins")
    stack = await a_habit_stack(world, "Morning routine", leaving, staying)

    changed = await _assign(world, stack, staying, joining)

    assert {habit.ref_id for habit in changed} == {leaving.ref_id, joining.ref_id}
    assert (await load_habit(world, leaving)).stack_ref_id is None
    assert (await load_habit(world, staying)).stack_ref_id == stack.ref_id
    assert (await load_habit(world, joining)).stack_ref_id == stack.ref_id
    assert (await load_habit(world, staying)).version == staying.version + 1


async def test_a_habit_moves_from_another_stack(world: World) -> None:
    """A habit is in one stack at a time."""
    habit = await a_habit(world)
    first = await a_habit_stack(world, "Morning routine", habit)
    second = await a_habit_stack(world, "Sunday cleaning")

    await _assign(world, second, habit)

    assert (await load_habit(world, habit)).stack_ref_id == second.ref_id
    async with world.uow() as uow:
        in_first = await uow.get_for(Habit).find_all_generic(
            parent_ref_id=None, allow_archived=True, stack_ref_id=first.ref_id
        )
    assert in_first == []


async def test_no_habits_empties_the_stack(world: World) -> None:
    """And nothing else changes."""
    habit = await a_habit(world)
    stack = await a_habit_stack(world, "Morning routine", habit)

    changed = await _assign(world, stack)

    assert [it.ref_id for it in changed] == [habit.ref_id]
    assert (await load_habit(world, habit)).stack_ref_id is None
