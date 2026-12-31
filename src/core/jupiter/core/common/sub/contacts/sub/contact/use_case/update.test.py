"""Tests for renaming a contact."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.contact.use_case.update import (
    ContactUpdateArgs,
    ContactUpdateUseCase,
)
from jupiter.core.common.sub.contacts.testing.builders import create_contact
from jupiter.core.testing.world import World
from jupiter.framework.update_action import UpdateAction


async def test_renames_the_contact(world: World) -> None:
    """By its id."""
    contact = await create_contact(world, "home")

    result = await world.execute(
        ContactUpdateUseCase,
        ContactUpdateArgs(
            ref_id=contact.ref_id, name=UpdateAction.change_to(ContactName("house"))
        ),
    )

    assert result.updated_contact.name == ContactName("house")


async def test_another_user_cannot_rename_it(world: World) -> None:
    """A contact belongs to its workspace."""
    contact = await create_contact(world, "home")
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            ContactUpdateUseCase,
            ContactUpdateArgs(
                ref_id=contact.ref_id, name=UpdateAction.change_to(ContactName("x"))
            ),
            as_user=other_user,
        )
