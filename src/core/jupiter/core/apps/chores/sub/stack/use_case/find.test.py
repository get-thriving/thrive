"""Tests for finding chore stacks."""

from typing import Any

import pytest
from jupiter.core.apps.chores.sub.stack.use_case.archive import (
    ChoreStackArchiveArgs,
    ChoreStackArchiveUseCase,
)
from jupiter.core.apps.chores.sub.stack.use_case.find import (
    ChoreStackFindArgs,
    ChoreStackFindResult,
    ChoreStackFindUseCase,
)
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    chore_stack_link,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError


async def _find(
    world: World, *, as_user: EntityId | None = None, **options: Any
) -> ChoreStackFindResult:
    fields: dict[str, Any] = {
        "allow_archived": None,
        "include_tags": None,
        "include_notes": None,
        "include_life_plan": None,
        "include_chores": None,
        "filter_ref_ids": None,
        "filter_aspect_ref_ids": None,
    }
    fields.update(options)
    return await world.execute(
        ChoreStackFindUseCase, ChoreStackFindArgs(**fields), as_user=as_user
    )


def _names(result: ChoreStackFindResult) -> list[str]:
    return sorted(str(entry.chore_stack.name) for entry in result.entries)


async def test_nothing_is_found_when_there_is_nothing(world: World) -> None:
    """No entries."""
    assert (await _find(world)).entries == []


async def test_plain_entries_carry_contacts_location_and_owner(world: World) -> None:
    """But none of what has to be asked for."""
    stack = await a_chore_stack(world, "Saturday cleaning", await a_chore(world))
    await dress_up(world, chore_stack_link(stack))

    (entry,) = (await _find(world)).entries

    assert entry.chore_stack.ref_id == stack.ref_id
    assert [str(contact.name) for contact in entry.contacts] == ["Grace"]
    assert entry.location is not None
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.user_ref_id == world.user_ref_id
    assert (entry.tags, entry.note, entry.chores) == ([], None, None)
    assert (entry.aspect, entry.chapter, entry.goal) == (None, None, None)


async def test_entries_carry_what_is_asked_for(world: World) -> None:
    """Each with its own chores, tags, note and life plan."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    chore = await a_chore(world)
    dressed = await a_chore_stack(world, "Saturday cleaning", chore)
    await dress_up(world, chore_stack_link(dressed))
    plain = await a_chore_stack(
        world,
        "Running",
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )

    result = await _find(
        world,
        include_tags=True,
        include_notes=True,
        include_life_plan=True,
        include_chores=True,
    )

    entries = {entry.chore_stack.ref_id: entry for entry in result.entries}
    dressed_entry, plain_entry = entries[dressed.ref_id], entries[plain.ref_id]
    assert [it.ref_id for it in dressed_entry.chores or []] == [chore.ref_id]
    assert [str(tag.name) for tag in dressed_entry.tags] == ["home"]
    assert dressed_entry.note is not None
    assert dressed_entry.aspect is not None
    assert (plain_entry.chores, plain_entry.tags, plain_entry.note) == ([], [], None)
    assert (plain_entry.aspect, plain_entry.chapter, plain_entry.goal) == (
        aspect,
        chapter,
        goal,
    )


async def test_stacks_are_filtered_as_asked(world: World) -> None:
    """By id and by aspect."""
    aspect = await an_aspect(world)
    cleaning = await a_chore_stack(world, "Saturday cleaning")
    await a_chore_stack(world, "Running", aspect_ref_id=aspect.ref_id)

    assert _names(await _find(world, filter_ref_ids=[cleaning.ref_id])) == [
        "Saturday cleaning"
    ]
    assert _names(await _find(world, filter_aspect_ref_ids=[aspect.ref_id])) == [
        "Running"
    ]


async def test_archived_stacks_are_found_only_when_asked(world: World) -> None:
    """Along with the rest."""
    await a_chore_stack(world, "Kept")
    gone = await a_chore_stack(world, "Gone")
    await world.execute(
        ChoreStackArchiveUseCase, ChoreStackArchiveArgs(ref_id=gone.ref_id)
    )

    assert _names(await _find(world)) == ["Kept"]
    assert _names(await _find(world, allow_archived=True)) == ["Gone", "Kept"]


async def test_shared_stacks_are_found_with_their_owner(world: World) -> None:
    """By those they are shared with."""
    bob = await another_user(world)
    stack = await a_chore_stack(world)
    await a_chore_stack(world, "Private")
    await invite(world, chore_stack_link(stack), bob, level=AccessLevel.READER)

    (entry,) = (await _find(world, as_user=bob)).entries

    assert entry.chore_stack.ref_id == stack.ref_id
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.user_ref_id == bob


async def test_without_a_life_plan_there_are_no_aspects_to_filter_by(
    world: World,
) -> None:
    """Asking to is refused."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _find(world, filter_aspect_ref_ids=[])
