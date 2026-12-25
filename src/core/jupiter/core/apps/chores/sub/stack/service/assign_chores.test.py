"""Tests for the service that sets the chores of a stack."""

from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.sub.stack.root import ChoreStack
from jupiter.core.apps.chores.sub.stack.service.assign_chores import (
    ChoreStackAssignChoresService,
)
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    load_chore,
)
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _assign(world: World, stack: ChoreStack, *chores: Chore) -> list[Chore]:
    async with world.uow() as uow:
        return await ChoreStackAssignChoresService().do_it(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            stack,
            [await load_chore(world, chore) for chore in chores],
        )


async def test_the_stack_gets_exactly_the_chores_given(world: World) -> None:
    """Those not given leave it, the new ones join, the others are left alone."""
    leaving = await a_chore(world, "Dust the shelves")
    staying = await a_chore(world, "Water the plants")
    joining = await a_chore(world, "Take out the bins")
    stack = await a_chore_stack(world, "Saturday cleaning", leaving, staying)

    changed = await _assign(world, stack, staying, joining)

    assert {chore.ref_id for chore in changed} == {leaving.ref_id, joining.ref_id}
    assert (await load_chore(world, leaving)).stack_ref_id is None
    assert (await load_chore(world, staying)).stack_ref_id == stack.ref_id
    assert (await load_chore(world, joining)).stack_ref_id == stack.ref_id
    assert (await load_chore(world, staying)).version == staying.version + 1


async def test_a_chore_moves_from_another_stack(world: World) -> None:
    """A chore is in one stack at a time."""
    chore = await a_chore(world)
    first = await a_chore_stack(world, "Saturday cleaning", chore)
    second = await a_chore_stack(world, "Sunday cleaning")

    await _assign(world, second, chore)

    assert (await load_chore(world, chore)).stack_ref_id == second.ref_id
    async with world.uow() as uow:
        in_first = await uow.get_for(Chore).find_all_generic(
            parent_ref_id=None, allow_archived=True, stack_ref_id=first.ref_id
        )
    assert in_first == []


async def test_no_chores_empties_the_stack(world: World) -> None:
    """And nothing else changes."""
    chore = await a_chore(world)
    stack = await a_chore_stack(world, "Saturday cleaning", chore)

    changed = await _assign(world, stack)

    assert [it.ref_id for it in changed] == [chore.ref_id]
    assert (await load_chore(world, chore)).stack_ref_id is None
