"""Tests for removing a note."""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.notes.service.archive import NoteArchiveService
from jupiter.core.common.sub.notes.service.remove import NoteRemoveService
from jupiter.core.common.sub.notes.testing.builders import (
    a_chore,
    create_note,
    working_mem_note_of,
)
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError


async def _is_gone(world: World, note: Note) -> bool:
    async with world.uow() as uow:
        found = await uow.get_for(Note).load_optional_by_id(
            note.ref_id, allow_archived=True
        )
    return found is None


async def test_removing_a_note_takes_it_out_of_storage(world: World) -> None:
    """For good."""
    note = await create_note(world, await a_chore(world))

    async with world.uow() as uow:
        await NoteRemoveService().remove(world.domain_context(), uow, note)

    assert await _is_gone(world, note)


async def test_a_note_that_is_its_owners_body_goes_only_with_it(world: World) -> None:
    """Unless the owner is being removed too."""
    note = await working_mem_note_of(world)

    async with world.uow() as uow:
        with pytest.raises(
            InputValidationError, match="cannot be removed independently"
        ):
            await NoteRemoveService().remove(world.domain_context(), uow, note)
    assert not await _is_gone(world, note)

    async with world.uow() as uow:
        await NoteRemoveService().remove(
            world.domain_context(), uow, note, root_is_removed=True
        )
    assert await _is_gone(world, note)


async def test_the_note_of_an_owner_is_removed_with_it(world: World) -> None:
    """An owner without a note has nothing to remove."""
    chore = await a_chore(world)
    async with world.uow() as uow:
        await NoteRemoveService().remove_for_owner(world.domain_context(), uow, chore)

    note = await create_note(world, chore)
    async with world.uow() as uow:
        await NoteRemoveService().remove_for_owner(world.domain_context(), uow, chore)

    assert await _is_gone(world, note)


async def test_an_archived_note_is_removed_with_its_owner(world: World) -> None:
    """Owners are archived before they are removed, and their notes with them."""
    chore = await a_chore(world)
    note = await create_note(world, chore)
    async with world.uow() as uow:
        await NoteArchiveService().archive_for_owner(
            world.domain_context(), uow, chore, JupiterArchivalReason.USER
        )

    async with world.uow() as uow:
        await NoteRemoveService().remove_for_owner(world.domain_context(), uow, chore)

    assert await _is_gone(world, note)


async def test_the_body_of_an_owner_goes_only_with_the_owner(world: World) -> None:
    """Removing it by its owner alone is refused."""
    note = await working_mem_note_of(world)

    async with world.uow() as uow:
        with pytest.raises(
            InputValidationError, match="cannot be removed independently"
        ):
            await NoteRemoveService().remove_for_owner(
                world.domain_context(), uow, note.owner
            )
        await NoteRemoveService().remove_for_owner(
            world.domain_context(), uow, note.owner, root_is_removed=True
        )

    assert await _is_gone(world, note)
