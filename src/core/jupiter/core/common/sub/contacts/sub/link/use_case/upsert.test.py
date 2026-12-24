"""Tests for putting contacts on an entity."""

import pytest
from jupiter.core.apps.prm.testing.builders import a_person, person_link
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.common.sub.contacts.sub.link.use_case.upsert import (
    ContactLinkUpsertArgs,
    ContactLinkUpsertUseCase,
)
from jupiter.core.common.sub.contacts.testing.builders import (
    a_chore,
    contact_domain_ref_id,
    create_contact,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError


async def _contact(world: World, owner: EntityLink, *names: str) -> list[str]:
    result = await world.execute(
        ContactLinkUpsertUseCase,
        ContactLinkUpsertArgs(
            owner=owner, contact_names={ContactName(name) for name in names}
        ),
    )
    async with world.uow() as uow:
        contacts = await uow.get_for(Contact).find_all_generic(
            parent_ref_id=None,
            allow_archived=False,
            ref_id=result.contact_link.contacts_ref_ids,
        )
    return sorted(str(contact.name) for contact in contacts)


async def test_contacts_an_entity_making_the_contacts_it_needs(world: World) -> None:
    """A name with no contact yet gets one."""
    chore = await a_chore(world)

    assert await _contact(world, chore, "home", "weekly") == ["home", "weekly"]


async def test_reuses_the_contacts_that_exist(world: World) -> None:
    """A name is one contact in the workspace."""
    home = await create_contact(world, "home")
    chore = await a_chore(world)

    result = await world.execute(
        ContactLinkUpsertUseCase,
        ContactLinkUpsertArgs(owner=chore, contact_names={ContactName("home")}),
    )

    assert result.contact_link.contacts_ref_ids == [home.ref_id]
    async with world.uow() as uow:
        contacts = await uow.get_for(Contact).find_all(
            await contact_domain_ref_id(world)
        )
    assert len(contacts) == 1


async def test_contactging_again_replaces_the_contacts(world: World) -> None:
    """The link is the contacts the entity has now."""
    chore = await a_chore(world)
    await _contact(world, chore, "home", "weekly")

    assert await _contact(world, chore, "garden") == ["garden"]


async def test_an_entity_that_cannot_be_contactged_is_refused(world: World) -> None:
    """Only the kinds of entities contacts make sense for."""
    with pytest.raises(InputValidationError):
        await world.execute(
            ContactLinkUpsertUseCase,
            ContactLinkUpsertArgs(
                owner=EntityLink.std(NamedEntityTag.EMAIL_TASK.value, EntityId("1")),
                contact_names={ContactName("home")},
            ),
        )


async def test_another_user_cannot_contact_the_users_entities(world: World) -> None:
    """Contacts are a namespace of one workspace."""
    chore = await a_chore(world)
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            ContactLinkUpsertUseCase,
            ContactLinkUpsertArgs(owner=chore, contact_names={ContactName("mine")}),
            as_user=other_user,
        )


async def test_a_persons_contact_is_not_changed_here(world: World) -> None:
    """It changes with the person."""
    grace = await a_person(world)

    with pytest.raises(InputValidationError, match="changes with the person"):
        await world.execute(
            ContactLinkUpsertUseCase,
            ContactLinkUpsertArgs(owner=person_link(grace), contact_names=set()),
        )
