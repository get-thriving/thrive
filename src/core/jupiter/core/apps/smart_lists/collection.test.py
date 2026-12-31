"""Tests for the smart lists of a workspace."""

from jupiter.core.apps.smart_lists.collection import SmartListCollection
from jupiter.core.apps.smart_lists.root import SmartList
from jupiter.core.apps.smart_lists.testing.builders import a_smart_list
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def test_a_new_collection_belongs_to_its_workspace() -> None:
    """It holds the smart lists of one workspace."""
    collection = SmartListCollection.new_smart_list_collection(
        make_domain_context(), EntityId("3")
    )

    assert collection.workspace.ref_id == EntityId("3")


async def test_each_workspace_has_one_holding_its_smart_lists(world: World) -> None:
    """It is made with the workspace, and smart lists go in it."""
    smart_list = await a_smart_list(world)

    async with world.uow() as uow:
        collection = await uow.get_for(SmartListCollection).load_by_parent(
            world.workspace_ref_id
        )
        smart_lists = await uow.get_for(SmartList).find_all(collection.ref_id)

    assert [found.ref_id for found in smart_lists] == [smart_list.ref_id]
