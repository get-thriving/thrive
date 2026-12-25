"""Tests for the inbox tasks of a workspace."""

from jupiter.core.common.sub.inbox_tasks.collection import InboxTaskCollection
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def test_a_new_collection_belongs_to_its_workspace() -> None:
    """It holds the inbox tasks of one workspace."""
    collection = InboxTaskCollection.new_inbox_task_collection(
        make_domain_context(), EntityId("3")
    )

    assert collection.workspace.ref_id == EntityId("3")


async def test_each_workspace_has_one(world: World) -> None:
    """It is made with the workspace."""
    async with world.uow() as uow:
        collection = await uow.get_for(InboxTaskCollection).load_by_parent(
            world.workspace_ref_id
        )

    assert collection.workspace.ref_id == world.workspace_ref_id
