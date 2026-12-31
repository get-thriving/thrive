"""Tests for making a note on an entity."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.notes.testing.builders import (
    a_chore,
    create_note,
    note_collection_ref_id,
    paragraph,
)
from jupiter.core.testing.world import World


async def test_a_note_is_made_on_an_entity(world: World) -> None:
    """In the workspace's notes."""
    chore = await a_chore(world)

    note = await create_note(world, chore, [paragraph("Buy milk")])

    async with world.uow() as uow:
        stored = await uow.get_for(Note).load_by_id(note.ref_id)
    assert stored.owner == chore
    assert stored.content == [paragraph("Buy milk")]
    assert stored.note_collection.ref_id == await note_collection_ref_id(world)


async def test_another_user_cannot_add_a_note_to_my_entity(world: World) -> None:
    """Not without it being shared with them."""
    chore = await a_chore(world)
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await create_note(world, chore, as_user=bob)
