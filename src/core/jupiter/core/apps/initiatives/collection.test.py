"""Tests for the initiatives of a workspace."""

from jupiter.core.apps.initiatives.collection import InitiativeCollection
from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.testing.builders import an_initiative
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def test_a_new_collection_belongs_to_its_workspace() -> None:
    """It holds the initiatives of one workspace."""
    collection = InitiativeCollection.new_initiative_collection(
        make_domain_context(), EntityId("3")
    )

    assert collection.workspace.ref_id == EntityId("3")


async def test_each_workspace_has_one_holding_its_initiatives(world: World) -> None:
    """It is made with the workspace, and initiatives go in it."""
    initiative = await an_initiative(world)

    async with world.uow() as uow:
        collection = await uow.get_for(InitiativeCollection).load_by_parent(
            world.workspace_ref_id
        )
        initiatives = await uow.get_for(Initiative).find_all(collection.ref_id)

    assert initiatives == [initiative]
