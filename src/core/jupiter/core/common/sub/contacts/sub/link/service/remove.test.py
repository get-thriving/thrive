"""Tests for removing the contacts of an entity."""

from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.common.sub.contacts.sub.link.root import ContactLinkRepository
from jupiter.core.common.sub.contacts.sub.link.service.remove import (
    ContactLinkRemoveService,
)
from jupiter.core.common.sub.contacts.sub.link.use_case.upsert import (
    ContactLinkUpsertArgs,
    ContactLinkUpsertUseCase,
)
from jupiter.core.common.sub.contacts.testing.builders import (
    a_chore,
    contact_domain_ref_id,
)
from jupiter.core.testing.world import World


async def test_removes_the_link_and_keeps_the_contacts(world: World) -> None:
    """The contacts are the workspace's, the link was the entity's."""
    chore = await a_chore(world)
    await world.execute(
        ContactLinkUpsertUseCase,
        ContactLinkUpsertArgs(owner=chore, contact_names={ContactName("home")}),
    )

    async with world.uow() as uow:
        await ContactLinkRemoveService().remove_for_entity(
            world.domain_context(), uow, chore
        )
        link = await uow.get(ContactLinkRepository).load_optional_for_owner(chore)
        contacts = await uow.get_for(Contact).find_all(
            await contact_domain_ref_id(world)
        )

    assert link is None
    assert [str(contact.name) for contact in contacts] == ["home"]


async def test_does_nothing_for_an_owner_with_no_contacts(world: World) -> None:
    """There is nothing to remove."""
    chore = await a_chore(world)

    async with world.uow() as uow:
        await ContactLinkRemoveService().remove_for_entity(
            world.domain_context(), uow, chore
        )
        link = await uow.get(ContactLinkRepository).load_optional_for_owner(chore)

    assert link is None
