"""Tests for loading a note."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.notes.testing.builders import (
    a_chore,
    create_note,
    paragraph,
)
from jupiter.core.common.sub.notes.use_case.archive import (
    NoteArchiveArgs,
    NoteArchiveUseCase,
)
from jupiter.core.common.sub.notes.use_case.load import NoteLoadArgs, NoteLoadUseCase
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_note_is_loaded_with_the_user_who_owns_it(world: World) -> None:
    """Who is the owner of the entity it is on."""
    note = await create_note(world, await a_chore(world), [paragraph("Hi")])

    result = await world.execute(
        NoteLoadUseCase, NoteLoadArgs(ref_id=note.ref_id, allow_archived=False)
    )

    assert result.note.ref_id == note.ref_id
    assert result.note.content == [paragraph("Hi")]
    assert result.owner.ref_id == world.user_ref_id


async def test_an_archived_note_is_loaded_only_when_asked_for(world: World) -> None:
    """Otherwise it is not found."""
    note = await create_note(world, await a_chore(world))
    await world.execute(NoteArchiveUseCase, NoteArchiveArgs(ref_id=note.ref_id))

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            NoteLoadUseCase, NoteLoadArgs(ref_id=note.ref_id, allow_archived=False)
        )
    result = await world.execute(
        NoteLoadUseCase, NoteLoadArgs(ref_id=note.ref_id, allow_archived=True)
    )
    assert result.note.archived


async def test_another_user_cannot_load_my_note(world: World) -> None:
    """Not without the entity being shared with them."""
    note = await create_note(world, await a_chore(world))
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            NoteLoadUseCase,
            NoteLoadArgs(ref_id=note.ref_id, allow_archived=False),
            as_user=bob,
        )
