"""Tests for the chores of a workspace."""

from jupiter.core.apps.chores.collection import ChoreCollection
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.sub.stack.root import ChoreStack
from jupiter.core.apps.chores.testing.builders import a_chore, a_chore_stack
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def test_a_new_collection_belongs_to_its_workspace() -> None:
    """It holds the chores of one workspace."""
    collection = ChoreCollection.new_chore_collection(
        make_domain_context(), EntityId("3")
    )

    assert collection.workspace.ref_id == EntityId("3")


async def test_each_workspace_has_one_holding_its_chores_and_stacks(
    world: World,
) -> None:
    """It is made with the workspace, and chores and their stacks go in it."""
    chore = await a_chore(world)
    stack = await a_chore_stack(world)

    async with world.uow() as uow:
        collection = await uow.get_for(ChoreCollection).load_by_parent(
            world.workspace_ref_id
        )
        chores = await uow.get_for(Chore).find_all(collection.ref_id)
        stacks = await uow.get_for(ChoreStack).find_all(collection.ref_id)

    assert [found.ref_id for found in chores] == [chore.ref_id]
    assert [found.ref_id for found in stacks] == [stack.ref_id]
