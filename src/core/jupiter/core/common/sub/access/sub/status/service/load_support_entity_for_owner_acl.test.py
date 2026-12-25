"""Tests for loading a support entity through access to what it is about."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.sub.status.service.load_support_entity_for_owner_acl import (
    LoadSupportEntityForOwnerAclService,
)
from jupiter.core.common.sub.access.testing.builders import a_todo, invite
from jupiter.core.common.sub.notes.collection import NoteCollection
from jupiter.core.common.sub.notes.root import ALLOWED_NOTE_OWNER_TYPES, Note
from jupiter.core.common.sub.notes.testing.builders import create_note
from jupiter.core.testing.world import World, concept_registry
from jupiter.framework.base.entity_id import EntityId


async def _load(
    world: World, ref_id: EntityId, user: EntityId, workspace: EntityId
) -> tuple[NoteCollection, Note]:
    async with world.uow() as uow:
        return await LoadSupportEntityForOwnerAclService(concept_registry()).do_it(
            uow,
            NoteCollection,
            Note,
            ref_id,
            user,
            workspace,
            ALLOWED_NOTE_OWNER_TYPES,
            AccessLevel.READER,
        )


async def test_the_note_of_an_entity_is_loaded_by_its_owner(world: World) -> None:
    """With the collection it is in."""
    todo = await a_todo(world)
    note = await create_note(world, todo)

    collection, loaded = await _load(
        world, note.ref_id, world.user_ref_id, world.workspace_ref_id
    )

    assert loaded.ref_id == note.ref_id
    assert loaded.parent_ref_id == collection.ref_id


async def test_and_by_who_the_entity_is_shared_with(world: World) -> None:
    """From the owner's collection."""
    bob, bobs_workspace = await world.sign_up(EmailAddress("bob@example.com"))
    todo = await a_todo(world)
    note = await create_note(world, todo)
    await invite(world, todo, bob)

    collection, loaded = await _load(world, note.ref_id, bob, bobs_workspace)

    assert loaded.ref_id == note.ref_id
    assert collection.ref_id == loaded.parent_ref_id


async def test_but_not_by_anyone_else(world: World) -> None:
    """Who has no access to the entity."""
    bob, bobs_workspace = await world.sign_up(EmailAddress("bob@example.com"))
    todo = await a_todo(world)
    note = await create_note(world, todo)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, note.ref_id, bob, bobs_workspace)
