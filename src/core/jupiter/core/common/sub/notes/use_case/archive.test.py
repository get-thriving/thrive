"""Tests for archiving a note."""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.notes.testing.builders import (
    a_chore,
    create_note,
    working_mem_note_of,
)
from jupiter.core.common.sub.notes.use_case.archive import (
    NoteArchiveArgs,
    NoteArchiveUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError


async def test_a_note_is_archived_by_the_user(world: World) -> None:
    """It stays, archived."""
    note = await create_note(world, await a_chore(world))

    await world.execute(NoteArchiveUseCase, NoteArchiveArgs(ref_id=note.ref_id))

    async with world.uow() as uow:
        stored = await uow.get_for(Note).load_by_id(note.ref_id, allow_archived=True)
    assert stored.archived
    assert (
        stored.get_archival_reason(JupiterArchivalReason) is JupiterArchivalReason.USER
    )


async def test_a_note_that_is_its_owners_body_is_not_archived(world: World) -> None:
    """The working memory's note goes with the working memory."""
    note = await working_mem_note_of(world)

    with pytest.raises(InputValidationError, match="cannot be archived independently"):
        await world.execute(NoteArchiveUseCase, NoteArchiveArgs(ref_id=note.ref_id))


async def test_another_user_cannot_archive_my_note(world: World) -> None:
    """Not without the entity being shared with them."""
    note = await create_note(world, await a_chore(world))
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            NoteArchiveUseCase, NoteArchiveArgs(ref_id=note.ref_id), as_user=bob
        )
