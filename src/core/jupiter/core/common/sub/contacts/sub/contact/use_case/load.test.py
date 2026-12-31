"""Tests for loading a contact."""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.common.sub.contacts.sub.contact.use_case.load import (
    ContactLoadArgs,
    ContactLoadUseCase,
)
from jupiter.core.common.sub.contacts.testing.builders import create_contact
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_loads_a_contact(world: World) -> None:
    """By its id."""
    contact = await create_contact(world, "home")

    result = await world.execute(
        ContactLoadUseCase, ContactLoadArgs(contact.ref_id, None)
    )

    assert result.contact.name == ContactName("home")


async def test_loads_an_archived_contact_only_when_asked(world: World) -> None:
    """Archived contacts are hidden by default."""
    contact = await create_contact(world, "home")
    async with world.uow() as uow:
        await uow.get_for(Contact).save(
            contact.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    with pytest.raises(EntityNotFoundError):
        await world.execute(ContactLoadUseCase, ContactLoadArgs(contact.ref_id, None))
    result = await world.execute(
        ContactLoadUseCase, ContactLoadArgs(contact.ref_id, True)
    )
    assert result.contact.archived


async def test_another_user_cannot_load_it(world: World) -> None:
    """A contact belongs to its workspace."""
    contact = await create_contact(world, "home")
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            ContactLoadUseCase,
            ContactLoadArgs(contact.ref_id, None),
            as_user=other_user,
        )
