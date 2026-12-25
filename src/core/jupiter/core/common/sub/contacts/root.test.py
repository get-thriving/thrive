"""Tests for the contacts of a workspace."""

from jupiter.core.common.sub.contacts.root import ContactDomain
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def test_a_new_domain_belongs_to_its_workspace() -> None:
    """It holds the contacts of one workspace."""
    domain = ContactDomain.new_contact_domain(make_domain_context(), EntityId("3"))

    assert domain.workspace.ref_id == EntityId("3")


async def test_each_workspace_has_one(world: World) -> None:
    """It is made with the workspace."""
    async with world.uow() as uow:
        domain = await uow.get_for(ContactDomain).load_by_parent(world.workspace_ref_id)

    assert domain.workspace.ref_id == world.workspace_ref_id
