"""Tests for finding the contacts of a workspace."""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.common.sub.contacts.sub.contact.use_case.find import (
    ContactFindArgs,
    ContactFindUseCase,
)
from jupiter.core.common.sub.contacts.testing.builders import create_contact
from jupiter.core.testing.world import World


async def _names(world: World, args: ContactFindArgs) -> list[str]:
    result = await world.execute(ContactFindUseCase, args)
    return sorted(str(contact.name) for contact in result.contacts)


async def test_finds_the_contacts_not_archived(world: World) -> None:
    """Unless asked for the archived ones too."""
    await create_contact(world, "home")
    work = await create_contact(world, "work")
    async with world.uow() as uow:
        await uow.get_for(Contact).save(
            work.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    assert await _names(world, ContactFindArgs(None, None)) == ["home"]
    assert await _names(world, ContactFindArgs(True, None)) == ["home", "work"]


async def test_finds_only_the_contacts_asked_for(world: World) -> None:
    """By their ids."""
    home = await create_contact(world, "home")
    await create_contact(world, "work")

    assert await _names(world, ContactFindArgs(None, [home.ref_id])) == ["home"]


async def test_finds_only_the_contacts_of_the_users_workspace(world: World) -> None:
    """Not another user's."""
    await create_contact(world, "home")
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    await create_contact(world, "bobs", as_user=other_user)

    assert await _names(world, ContactFindArgs(None, None)) == ["home"]
