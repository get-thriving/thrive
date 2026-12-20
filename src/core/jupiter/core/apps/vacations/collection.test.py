"""Tests for the vacations of a workspace."""

from jupiter.core.apps.vacations.collection import VacationCollection
from jupiter.core.apps.vacations.sub.travel_wish.root import TravelWish
from jupiter.core.apps.vacations.sub.vacation.root import Vacation
from jupiter.core.apps.vacations.testing.builders import a_travel_wish, a_vacation
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def test_a_new_collection_belongs_to_its_workspace() -> None:
    """It holds the vacations and travel wishes of one workspace."""
    collection = VacationCollection.new_vacation_collection(
        make_domain_context(), EntityId("3")
    )

    assert collection.workspace.ref_id == EntityId("3")


async def test_each_workspace_has_one_holding_its_vacations(world: World) -> None:
    """It is made with the workspace, and vacations and wishes go in it."""
    vacation = (await a_vacation(world)).new_vacation
    wish = await a_travel_wish(world)

    async with world.uow() as uow:
        collection = await uow.get_for(VacationCollection).load_by_parent(
            world.workspace_ref_id
        )
        vacations = await uow.get_for(Vacation).find_all(collection.ref_id)
        wishes = await uow.get_for(TravelWish).find_all(collection.ref_id)

    assert [v.ref_id for v in vacations] == [vacation.ref_id]
    assert [w.ref_id for w in wishes] == [wish.ref_id]
