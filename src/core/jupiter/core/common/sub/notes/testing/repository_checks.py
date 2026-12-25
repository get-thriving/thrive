"""What every repository of notes does, on each backend. See ADR 0027.

The repositories of SQLite and of Postgres are the same but for their SQL, so
their tests share these checks, each on a `World` of its own backend.
"""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.notes.root import Note, NoteRepository
from jupiter.core.common.sub.notes.testing.builders import (
    note_collection_ref_id,
    paragraph,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.repository import EntityNotFoundError

_CHORE_1 = EntityLink.std(NamedEntityTag.CHORE.value, EntityId("1"))
_CHORE_2 = EntityLink.std(NamedEntityTag.CHORE.value, EntityId("2"))
_CHORE_STACK_1 = EntityLink.std(NamedEntityTag.CHORE_STACK.value, EntityId("1"))
_HABIT_1 = EntityLink.std(NamedEntityTag.HABIT.value, EntityId("1"))


async def repository_is(world: World, note_repository: type) -> None:
    """The storage hands out the repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(NoteRepository), note_repository)


async def _store(
    world: World,
    owner: EntityLink,
    archival_reason: JupiterArchivalReason | None = None,
) -> Note:
    ctx = world.domain_context()
    async with world.uow() as uow:
        note = await uow.get_for(Note).create(
            Note.new_note(
                ctx,
                await note_collection_ref_id(world),
                owner,
                [paragraph(f"About {owner.the_type}")],
            )
        )
        if archival_reason is not None:
            note = await uow.get_for(Note).save(
                note.mark_archived(ctx, archival_reason)
            )
    return note


async def a_note_is_loaded_by_its_owner(world: World) -> None:
    """Archived ones as asked: not at all, all of them, or for some reasons."""
    note = await _store(world, _CHORE_1)
    archived = await _store(world, _CHORE_2, JupiterArchivalReason.GC)

    async with world.uow() as uow:
        repository = uow.get(NoteRepository)
        assert (await repository.load_for_owner(_CHORE_1)).ref_id == note.ref_id
        assert await repository.load_optional_for_owner(_HABIT_1) is None
        with pytest.raises(EntityNotFoundError):
            await repository.load_for_owner(_HABIT_1)
        assert await repository.load_optional_for_owner(_CHORE_2) is None
        for allow_archived in (
            True,
            JupiterArchivalReason.GC,
            [JupiterArchivalReason.USER, JupiterArchivalReason.GC],
        ):
            found = await repository.load_optional_for_owner(
                _CHORE_2, allow_archived=allow_archived
            )
            assert found is not None
            assert found.ref_id == archived.ref_id
        assert (
            await repository.load_optional_for_owner(
                _CHORE_2, allow_archived=JupiterArchivalReason.USER
            )
            is None
        )
        loaded = await repository.load_for_owner(_CHORE_2, allow_archived=True)
    assert loaded.content == [paragraph("About Chore")]


async def notes_are_found_in_a_collection_by_filters(world: World) -> None:
    """By id, by the type of their owner, or by their owner."""
    collection_ref_id = await note_collection_ref_id(world)
    async with world.uow() as uow:
        # Signing up makes some notes already, as that of the working memory.
        before = {
            note.ref_id
            for note in await uow.get(NoteRepository).find_all_for_note_collection(
                note_collection_ref_id=collection_ref_id, allow_archived=True
            )
        }
    chore_1 = await _store(world, _CHORE_1)
    chore_2 = await _store(world, _CHORE_2)
    stack = await _store(world, _CHORE_STACK_1)
    archived = await _store(world, _HABIT_1, JupiterArchivalReason.USER)

    async def ids(**filters: object) -> set[EntityId]:
        filters.setdefault("note_collection_ref_id", collection_ref_id)
        async with world.uow() as uow:
            notes = await uow.get(NoteRepository).find_all_for_note_collection(
                **filters  # type: ignore[arg-type]
            )
        return {note.ref_id for note in notes} - before

    assert await ids() == {chore_1.ref_id, chore_2.ref_id, stack.ref_id}
    assert await ids(allow_archived=True) == {
        chore_1.ref_id,
        chore_2.ref_id,
        stack.ref_id,
        archived.ref_id,
    }
    assert await ids(filter_ref_ids=[chore_2.ref_id]) == {chore_2.ref_id}
    assert await ids(filter_owner_types=["Chore"]) == {chore_1.ref_id, chore_2.ref_id}
    assert await ids(filter_owner_types=["ChoreStack", "Habit"]) == {stack.ref_id}
    assert await ids(filter_owners=[_CHORE_2, _CHORE_STACK_1]) == {
        chore_2.ref_id,
        stack.ref_id,
    }
    assert await ids(note_collection_ref_id=EntityId("999")) == set()
