"""Tests for finding habits."""

from typing import Any

import pytest
from jupiter.core.apps.habits.sub.habit.use_case.archive import (
    HabitArchiveArgs,
    HabitArchiveUseCase,
)
from jupiter.core.apps.habits.sub.habit.use_case.find import (
    HabitFindArgs,
    HabitFindResult,
    HabitFindUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    habit_link,
)
from jupiter.core.apps.habits.testing.dressed_up import a_dressed_up_habit
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError


async def _find(
    world: World, *, as_user: EntityId | None = None, **options: Any
) -> HabitFindResult:
    fields: dict[str, Any] = {
        "allow_archived": None,
        "include_tags": None,
        "include_life_plan": None,
        "include_inbox_tasks": None,
        "include_notes": None,
        "filter_ref_ids": None,
        "filter_aspect_ref_ids": None,
    }
    fields.update(options)
    return await world.execute(
        HabitFindUseCase, HabitFindArgs(**fields), as_user=as_user
    )


def _names(result: HabitFindResult) -> list[str]:
    return sorted(str(entry.habit.name) for entry in result.entries)


async def test_nothing_is_found_when_there_is_nothing(world: World) -> None:
    """No entries."""
    assert (await _find(world)).entries == []


async def test_plain_entries_carry_stack_contacts_location_and_owner(
    world: World,
) -> None:
    """But none of what has to be asked for."""
    habit = await a_dressed_up_habit(world)
    stack = await a_habit_stack(world, "Morning routine", habit)

    (entry,) = (await _find(world)).entries

    assert entry.habit.ref_id == habit.ref_id
    assert entry.stack is not None
    assert entry.stack.ref_id == stack.ref_id
    assert [str(contact.name) for contact in entry.contacts] == ["Grace"]
    assert entry.location is not None
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.user_ref_id == world.user_ref_id
    assert (entry.tags, entry.note, entry.inbox_tasks) == ([], None, None)
    assert (entry.aspect, entry.chapter, entry.goal) == (None, None, None)


async def test_entries_carry_what_is_asked_for(world: World) -> None:
    """Each with its own tags, note, tasks and life plan."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    dressed = await a_dressed_up_habit(world)
    plain = await a_habit(
        world,
        "Run",
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )

    result = await _find(
        world,
        include_tags=True,
        include_life_plan=True,
        include_inbox_tasks=True,
        include_notes=True,
    )

    entries = {entry.habit.ref_id: entry for entry in result.entries}
    dressed_entry, plain_entry = entries[dressed.ref_id], entries[plain.ref_id]
    assert [str(tag.name) for tag in dressed_entry.tags] == ["home"]
    assert dressed_entry.note is not None
    assert len(dressed_entry.inbox_tasks or []) == 1
    assert dressed_entry.aspect is not None
    assert (dressed_entry.chapter, dressed_entry.goal) == (None, None)
    assert (plain_entry.tags, plain_entry.note) == ([], None)
    assert len(plain_entry.inbox_tasks or []) == 1
    assert (plain_entry.aspect, plain_entry.chapter, plain_entry.goal) == (
        aspect,
        chapter,
        goal,
    )


async def test_habits_are_filtered_as_asked(world: World) -> None:
    """By id and by aspect."""
    aspect = await an_aspect(world)
    plants = await a_habit(world, "Read a book")
    await a_habit(world, "Run", aspect_ref_id=aspect.ref_id)

    assert _names(await _find(world, filter_ref_ids=[plants.ref_id])) == ["Read a book"]
    assert _names(await _find(world, filter_aspect_ref_ids=[aspect.ref_id])) == ["Run"]


async def test_archived_habits_are_found_only_when_asked(world: World) -> None:
    """Along with the rest."""
    await a_habit(world, "Kept")
    gone = await a_habit(world, "Gone")
    await world.execute(HabitArchiveUseCase, HabitArchiveArgs(ref_id=gone.ref_id))

    assert _names(await _find(world)) == ["Kept"]
    assert _names(await _find(world, allow_archived=True)) == ["Gone", "Kept"]


async def test_shared_habits_are_found_with_their_owner(world: World) -> None:
    """By those they are shared with."""
    bob = await another_user(world)
    habit = await a_habit(world)
    await a_habit(world, "Private")
    await invite(world, habit_link(habit), bob, level=AccessLevel.READER)

    (entry,) = (await _find(world, as_user=bob)).entries

    assert entry.habit.ref_id == habit.ref_id
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.user_ref_id == bob
    assert entry.access_status.access_level == AccessLevel.READER


async def test_without_a_life_plan_there_are_no_aspects_to_filter_by(
    world: World,
) -> None:
    """Asking to is refused."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _find(world, filter_aspect_ref_ids=[])
