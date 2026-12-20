"""Tests for the PRM of a workspace."""

from jupiter.core.apps.prm.root import MAX_CIRCLES_PER_PERSON, PRM
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def test_a_prm_belongs_to_a_workspace() -> None:
    """With a cap on the circles a person can be in."""
    prm = PRM.new_prm(make_domain_context(), workspace_ref_id=EntityId("7"))

    assert prm.workspace.ref_id == EntityId("7")
    assert prm.max_circles_per_person == MAX_CIRCLES_PER_PERSON


async def test_a_new_workspace_has_its_prm(world: World) -> None:
    """Empty."""
    async with world.uow() as uow:
        prm = await uow.get_for(PRM).load_by_parent(world.workspace_ref_id)
        persons = await uow.get_for(PRM.persons.the_type).find_all(prm.ref_id)

    assert persons == []
