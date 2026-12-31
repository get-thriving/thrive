"""Tests for archiving a note."""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.notes.service.archive import NoteArchiveService
from jupiter.core.common.sub.notes.testing.builders import (
    a_chore,
    create_note,
    working_mem_note_of,
)
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError


async def _reload(world: World, note: Note) -> Note:
    async with world.uow() as uow:
        return await uow.get_for(Note).load_by_id(note.ref_id, allow_archived=True)


async def test_archiving_a_note_marks_it_archived(world: World) -> None:
    """For the reason given."""
    note = await create_note(world, await a_chore(world))

    async with world.uow() as uow:
        await NoteArchiveService().archive(
            world.domain_context(), uow, note, JupiterArchivalReason.USER
        )

    archived = await _reload(world, note)
    assert archived.archived
    assert (
        archived.get_archival_reason(JupiterArchivalReason)
        is JupiterArchivalReason.USER
    )


async def test_archiving_an_archived_note_does_nothing(world: World) -> None:
    """It keeps the reason it was archived for."""
    note = await create_note(world, await a_chore(world))
    async with world.uow() as uow:
        await NoteArchiveService().archive(
            world.domain_context(), uow, note, JupiterArchivalReason.USER
        )
    archived = await _reload(world, note)

    async with world.uow() as uow:
        await NoteArchiveService().archive(
            world.domain_context(), uow, archived, JupiterArchivalReason.GC
        )

    again = await _reload(world, note)
    assert (
        again.get_archival_reason(JupiterArchivalReason) is JupiterArchivalReason.USER
    )
    assert again.version == archived.version


async def test_a_note_that_is_its_owners_body_is_not_archived_alone(
    world: World,
) -> None:
    """The working memory's note goes with the working memory."""
    working_mem_note = await working_mem_note_of(world)

    async with world.uow() as uow:
        with pytest.raises(
            InputValidationError, match="cannot be archived independently"
        ):
            await NoteArchiveService().archive(
                world.domain_context(),
                uow,
                working_mem_note,
                JupiterArchivalReason.USER,
            )


async def test_the_note_of_an_owner_is_archived_with_it(world: World) -> None:
    """Whatever kind of owner it is."""
    chore = await a_chore(world)
    note = await create_note(world, chore)

    async with world.uow() as uow:
        await NoteArchiveService().archive_for_owner(
            world.domain_context(), uow, chore, JupiterArchivalReason.USER
        )

    assert (await _reload(world, note)).archived


async def test_an_owner_without_a_note_has_nothing_to_archive(world: World) -> None:
    """And an archived note stays as it was."""
    chore = await a_chore(world)

    async with world.uow() as uow:
        await NoteArchiveService().archive_for_owner(
            world.domain_context(), uow, chore, JupiterArchivalReason.USER
        )

    note = await create_note(world, chore)
    async with world.uow() as uow:
        await NoteArchiveService().archive(
            world.domain_context(), uow, note, JupiterArchivalReason.USER
        )
    archived = await _reload(world, note)
    async with world.uow() as uow:
        await NoteArchiveService().archive_for_owner(
            world.domain_context(), uow, chore, JupiterArchivalReason.GC
        )

    assert (await _reload(world, note)).version == archived.version
