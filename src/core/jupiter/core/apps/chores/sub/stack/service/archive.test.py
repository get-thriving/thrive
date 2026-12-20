"""Tests for the service that archives a chore stack."""

from jupiter.core.apps.chores.sub.stack.root import ChoreStack
from jupiter.core.apps.chores.sub.stack.service.archive import ChoreStackArchiveService
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    chore_stack_link,
    load_chore,
    load_chore_stack,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _archive(world: World, stack: ChoreStack) -> None:
    async with world.uow() as uow:
        await ChoreStackArchiveService().do_it(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            await uow.get_for(ChoreStack).load_by_id(stack.ref_id, allow_archived=True),
            JupiterArchivalReason.USER,
        )


async def test_a_stack_is_archived_with_all_it_owns(world: World) -> None:
    """Its links, note and publishing, so nobody sees it."""
    stack = await a_chore_stack(world)
    await dress_up(world, chore_stack_link(stack), publish=True)

    await _archive(world, stack)

    archived = await load_chore_stack(world, stack)
    assert archived.archived
    assert (
        archived.get_archival_reason(JupiterArchivalReason)
        == JupiterArchivalReason.USER
    )
    hanging = await what_hangs_off(world, chore_stack_link(stack))
    assert hanging["inbox_tasks"] == []
    del hanging["inbox_tasks"]
    assert all(found == [True] for found in hanging.values()), hanging


async def test_its_chores_leave_it_and_stay(world: World) -> None:
    """They are on their own again."""
    chore = await a_chore(world)
    stack = await a_chore_stack(world, "Saturday cleaning", chore)

    await _archive(world, stack)

    left = await load_chore(world, chore)
    assert left.stack_ref_id is None
    assert not left.archived


async def test_archiving_twice_changes_nothing(world: World) -> None:
    """An archived stack is left as it is."""
    stack = await a_chore_stack(world)
    await _archive(world, stack)
    before = await load_chore_stack(world, stack)

    await _archive(world, stack)

    assert (await load_chore_stack(world, stack)).version == before.version
