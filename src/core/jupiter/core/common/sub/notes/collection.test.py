"""Tests for the notes of a workspace."""

from jupiter.core.common.sub.notes.collection import NoteCollection
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def test_a_new_collection_belongs_to_its_workspace() -> None:
    """It holds the notes of one workspace."""
    collection = NoteCollection.new_note_collection(
        make_domain_context(), EntityId("3")
    )

    assert collection.workspace.ref_id == EntityId("3")


async def test_each_workspace_has_one(world: World) -> None:
    """It is made with the workspace."""
    async with world.uow() as uow:
        collection = await uow.get_for(NoteCollection).load_by_parent(
            world.workspace_ref_id
        )

    assert collection.workspace.ref_id == world.workspace_ref_id
