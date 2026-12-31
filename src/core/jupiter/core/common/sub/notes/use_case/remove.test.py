"""Tests for removing a note."""

import pytest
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
from jupiter.core.common.sub.notes.use_case.remove import (
    NoteRemoveArgs,
    NoteRemoveUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError


async def test_a_note_is_removed_by_the_user(world: World) -> None:
    """It is gone for good."""
    note = await create_note(world, await a_chore(world))

    await world.execute(NoteRemoveUseCase, NoteRemoveArgs(ref_id=note.ref_id))

    async with world.uow() as uow:
        stored = await uow.get_for(Note).load_optional_by_id(
            note.ref_id, allow_archived=True
        )
    assert stored is None


async def test_a_note_that_is_its_owners_body_is_not_removed(world: World) -> None:
    """The working memory's note goes with the working memory."""
    note = await working_mem_note_of(world)

    with pytest.raises(InputValidationError, match="cannot be removed independently"):
        await world.execute(NoteRemoveUseCase, NoteRemoveArgs(ref_id=note.ref_id))


async def test_another_user_cannot_remove_my_note(world: World) -> None:
    """Not without the entity being shared with them."""
    note = await create_note(world, await a_chore(world))
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            NoteRemoveUseCase, NoteRemoveArgs(ref_id=note.ref_id), as_user=bob
        )
