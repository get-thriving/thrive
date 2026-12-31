"""Tests for changing a note."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.notes.testing.builders import (
    a_chore,
    create_note,
    paragraph,
)
from jupiter.core.common.sub.notes.use_case.update import (
    NoteUpdateArgs,
    NoteUpdateUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.update_action import UpdateAction


async def test_the_content_of_a_note_is_changed(world: World) -> None:
    """And stored."""
    note = await create_note(world, await a_chore(world), [paragraph("Hi")])

    result = await world.execute(
        NoteUpdateUseCase,
        NoteUpdateArgs(
            ref_id=note.ref_id, content=UpdateAction.change_to([paragraph("Bye")])
        ),
    )

    assert result.updated_note.content == [paragraph("Bye")]
    async with world.uow() as uow:
        stored = await uow.get_for(Note).load_by_id(note.ref_id)
    assert stored.content == [paragraph("Bye")]


async def test_another_user_cannot_change_my_note(world: World) -> None:
    """Not without the entity being shared with them."""
    note = await create_note(world, await a_chore(world))
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            NoteUpdateUseCase,
            NoteUpdateArgs(
                ref_id=note.ref_id, content=UpdateAction.change_to([paragraph("x")])
            ),
            as_user=bob,
        )
