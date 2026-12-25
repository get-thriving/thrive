"""Tests for finding the notes of a workspace."""

from jupiter.core.common.sub.notes.testing.builders import a_chore, create_note
from jupiter.core.common.sub.notes.use_case.archive import (
    NoteArchiveArgs,
    NoteArchiveUseCase,
)
from jupiter.core.common.sub.notes.use_case.find import NoteFindArgs, NoteFindUseCase
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _find(
    world: World,
    *,
    allow_archived: bool | None = None,
    owner_types: list[str] | None = None,
    ref_ids: list[EntityId] | None = None,
) -> set[EntityId]:
    result = await world.execute(
        NoteFindUseCase,
        NoteFindArgs(
            allow_archived=allow_archived,
            filter_owner_types=owner_types,
            filter_ref_ids=ref_ids,
        ),
    )
    return {note.ref_id for note in result.notes}


async def test_the_notes_of_the_workspace_are_found(world: World) -> None:
    """By the kind of their owner, and by their ids."""
    before = await _find(world)
    first = await create_note(world, await a_chore(world))
    second = await create_note(world, await a_chore(world))

    assert await _find(world) - before == {first.ref_id, second.ref_id}
    assert await _find(world, owner_types=[NamedEntityTag.CHORE.value]) == {
        first.ref_id,
        second.ref_id,
    }
    assert await _find(world, ref_ids=[second.ref_id]) == {second.ref_id}
    assert await _find(world, owner_types=[], ref_ids=[]) == await _find(world)


async def test_archived_notes_are_found_only_when_asked_for(world: World) -> None:
    """They are left out by default."""
    note = await create_note(world, await a_chore(world))
    await world.execute(NoteArchiveUseCase, NoteArchiveArgs(ref_id=note.ref_id))

    assert note.ref_id not in await _find(world)
    assert note.ref_id in await _find(world, allow_archived=True)
