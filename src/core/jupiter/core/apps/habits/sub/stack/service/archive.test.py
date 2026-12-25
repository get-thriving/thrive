"""Tests for the service that archives a habit stack."""

from jupiter.core.apps.habits.sub.stack.root import HabitStack
from jupiter.core.apps.habits.sub.stack.service.archive import HabitStackArchiveService
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    habit_stack_link,
    load_habit,
    load_habit_stack,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _archive(world: World, stack: HabitStack) -> None:
    async with world.uow() as uow:
        await HabitStackArchiveService().do_it(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            await uow.get_for(HabitStack).load_by_id(stack.ref_id, allow_archived=True),
            JupiterArchivalReason.USER,
        )


async def test_a_stack_is_archived_with_all_it_owns(world: World) -> None:
    """Its links, note and publishing, so nobody sees it."""
    stack = await a_habit_stack(world)
    await dress_up(world, habit_stack_link(stack), publish=True)

    await _archive(world, stack)

    archived = await load_habit_stack(world, stack)
    assert archived.archived
    assert (
        archived.get_archival_reason(JupiterArchivalReason)
        == JupiterArchivalReason.USER
    )
    hanging = await what_hangs_off(world, habit_stack_link(stack))
    assert hanging["inbox_tasks"] == []
    del hanging["inbox_tasks"]
    assert all(found == [True] for found in hanging.values()), hanging


async def test_its_habits_leave_it_and_stay(world: World) -> None:
    """They are on their own again."""
    habit = await a_habit(world)
    stack = await a_habit_stack(world, "Morning routine", habit)

    await _archive(world, stack)

    left = await load_habit(world, habit)
    assert left.stack_ref_id is None
    assert not left.archived


async def test_archiving_twice_changes_nothing(world: World) -> None:
    """An archived stack is left as it is."""
    stack = await a_habit_stack(world)
    await _archive(world, stack)
    before = await load_habit_stack(world, stack)

    await _archive(world, stack)

    assert (await load_habit_stack(world, stack)).version == before.version
