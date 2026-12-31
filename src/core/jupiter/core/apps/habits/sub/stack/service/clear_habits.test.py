"""Tests for the service that empties a habit stack."""

from jupiter.core.apps.habits.sub.stack.root import HabitStack
from jupiter.core.apps.habits.sub.stack.service.clear_habits import (
    HabitStackClearHabitsService,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    load_habit,
)
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _clear(world: World, stack: HabitStack) -> None:
    async with world.uow() as uow:
        await HabitStackClearHabitsService().do_it(
            world.domain_context(), uow, NoOpProgressReporter(), stack
        )


async def test_every_habit_leaves_the_stack(world: World) -> None:
    """And those of other stacks stay where they are."""
    first = await a_habit(world, "Dust the shelves")
    second = await a_habit(world, "Read a book")
    elsewhere = await a_habit(world, "Take out the bins")
    stack = await a_habit_stack(world, "Morning routine", first, second)
    other = await a_habit_stack(world, "Sunday cleaning", elsewhere)

    await _clear(world, stack)

    assert (await load_habit(world, first)).stack_ref_id is None
    assert (await load_habit(world, second)).stack_ref_id is None
    assert (await load_habit(world, elsewhere)).stack_ref_id == other.ref_id


async def test_an_empty_stack_is_cleared_without_harm(world: World) -> None:
    """There is nothing to do."""
    stack = await a_habit_stack(world)

    await _clear(world, stack)
