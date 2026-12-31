"""Tests for the big plans of a workspace."""

from jupiter.core.apps.big_plans.collection import BigPlanCollection
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def test_a_new_collection_belongs_to_its_workspace() -> None:
    """It holds the big plans of one workspace."""
    collection = BigPlanCollection.new_big_plan_collection(
        make_domain_context(), EntityId("3")
    )

    assert collection.workspace.ref_id == EntityId("3")


async def test_each_workspace_has_one_holding_its_big_plans(world: World) -> None:
    """It is made with the workspace, and big plans go in it."""
    big_plan = await a_big_plan(world)

    async with world.uow() as uow:
        collection = await uow.get_for(BigPlanCollection).load_by_parent(
            world.workspace_ref_id
        )
        big_plans = await uow.get_for(BigPlan).find_all(collection.ref_id)

    assert [found.ref_id for found in big_plans] == [big_plan.ref_id]
