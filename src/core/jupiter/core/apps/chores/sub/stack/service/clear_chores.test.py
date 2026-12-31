"""Tests for the service that empties a chore stack."""

from jupiter.core.apps.chores.sub.stack.root import ChoreStack
from jupiter.core.apps.chores.sub.stack.service.clear_chores import (
    ChoreStackClearChoresService,
)
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    load_chore,
)
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _clear(world: World, stack: ChoreStack) -> None:
    async with world.uow() as uow:
        await ChoreStackClearChoresService().do_it(
            world.domain_context(), uow, NoOpProgressReporter(), stack
        )


async def test_every_chore_leaves_the_stack(world: World) -> None:
    """And those of other stacks stay where they are."""
    first = await a_chore(world, "Dust the shelves")
    second = await a_chore(world, "Water the plants")
    elsewhere = await a_chore(world, "Take out the bins")
    stack = await a_chore_stack(world, "Saturday cleaning", first, second)
    other = await a_chore_stack(world, "Sunday cleaning", elsewhere)

    await _clear(world, stack)

    assert (await load_chore(world, first)).stack_ref_id is None
    assert (await load_chore(world, second)).stack_ref_id is None
    assert (await load_chore(world, elsewhere)).stack_ref_id == other.ref_id


async def test_an_empty_stack_is_cleared_without_harm(world: World) -> None:
    """There is nothing to do."""
    stack = await a_chore_stack(world)

    await _clear(world, stack)
