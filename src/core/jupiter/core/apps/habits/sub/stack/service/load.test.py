"""Tests for loading a habit stack with what hangs off it."""

from typing import Any

from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.stack.root import HabitStack
from jupiter.core.apps.habits.sub.stack.service.load import HabitStackLoadService
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    habit_stack_link,
)
from jupiter.core.apps.life_plan.testing.builders import the_root_aspect
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World


async def _load(world: World, stack: HabitStack, **options: Any) -> Any:
    async with world.uow() as uow:
        return await HabitStackLoadService().do_it(uow, stack, **options)


async def test_a_bare_stack_is_loaded(world: World) -> None:
    """In the root aspect, with no habits, and no access status."""
    stack = await a_habit_stack(world)

    result = await _load(world, stack)

    assert result.habit_stack == stack
    assert result.aspect == await the_root_aspect(world)
    assert (result.chapter, result.goal) == (None, None)
    assert (result.location, result.note, result.publish_entity) == (None, None, None)
    assert (result.habits, result.tags, result.contacts) == ([], [], [])
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is None


async def test_a_stack_is_loaded_with_what_hangs_off_it(world: World) -> None:
    """Its habits, links, note, publishing, and the asker's access."""
    habit = await a_habit(world)
    stack = await a_habit_stack(world, "Morning routine", habit)
    await dress_up(world, habit_stack_link(stack), publish=True)

    result = await _load(world, stack, user_ref_id=world.user_ref_id)

    assert [it.ref_id for it in result.habits] == [habit.ref_id]
    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert [str(contact.name) for contact in result.contacts] == ["Grace"]
    assert result.location is not None
    assert result.note is not None
    assert result.publish_entity is not None
    assert result.access_status is not None

    without_publishing = await _load(world, stack, include_publish_entity=False)
    assert without_publishing.publish_entity is None


async def test_archived_habits_come_only_when_asked(world: World) -> None:
    """As an archived stack is loaded."""
    kept = await a_habit(world, "Dust the shelves")
    gone = await a_habit(world, "Read a book")
    stack = await a_habit_stack(world, "Morning routine", kept, gone)
    async with world.uow() as uow:
        stored = await uow.get_for(Habit).load_by_id(gone.ref_id)
        await uow.get_for(Habit).save(
            stored.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    without = await _load(world, stack)
    with_archived = await _load(world, stack, allow_archived=True)

    assert [it.ref_id for it in without.habits] == [kept.ref_id]
    assert {it.ref_id for it in with_archived.habits} == {kept.ref_id, gone.ref_id}
