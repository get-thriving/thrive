"""Tests for making a contact."""

from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.common.sub.contacts.testing.builders import (
    contact_domain_ref_id,
    create_contact,
)
from jupiter.core.testing.world import World


async def test_makes_a_contact_in_the_workspace(world: World) -> None:
    """Under the contacts of the user's workspace."""
    contact = await create_contact(world, "home")

    async with world.uow() as uow:
        stored = await uow.get_for(Contact).load_by_id(contact.ref_id)
    assert stored.name == ContactName("home")
    assert stored.contact_domain.ref_id == await contact_domain_ref_id(world)
