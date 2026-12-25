"""Tests for removing a contact."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.contact.root import (
    Contact,
    ContactInSignificantUseError,
)
from jupiter.core.common.sub.contacts.sub.contact.use_case.remove import (
    ContactRemoveArgs,
    ContactRemoveUseCase,
)
from jupiter.core.common.sub.contacts.sub.link.root import (
    ContactLink,
    ContactLinkRepository,
)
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


async def test_takes_the_contact_off_the_entities_it_is_on(world: World) -> None:
    """The other contacts stay."""
    chore = await a_chore(world)
    link = (
        await world.execute(
            ContactLinkUpsertUseCase,
            ContactLinkUpsertArgs(
                owner=chore, contact_names={ContactName("home"), ContactName("weekly")}
            ),
        )
    ).contact_link
    async with world.uow() as uow:
        contacts = await uow.get_for(Contact).find_all_generic(
            parent_ref_id=None, allow_archived=False, ref_id=link.contacts_ref_ids
        )
    home = next(contact for contact in contacts if str(contact.name) == "home")
    weekly = next(contact for contact in contacts if str(contact.name) == "weekly")

    await world.execute(ContactRemoveUseCase, ContactRemoveArgs(ref_id=home.ref_id))

    async with world.uow() as uow:
        link_after = await uow.get(ContactLinkRepository).load_optional_for_owner(chore)
        home_after = await uow.get_for(Contact).load_optional_by_id(
            home.ref_id, allow_archived=True
        )
    assert link_after is not None
    assert link_after.contacts_ref_ids == [weekly.ref_id]
    assert home_after is None


async def test_another_user_cannot_remove_it(world: World) -> None:
    """A contact belongs to its workspace."""
    contact = await create_contact(world, "home")
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            ContactRemoveUseCase,
            ContactRemoveArgs(ref_id=contact.ref_id),
            as_user=other_user,
        )


async def test_a_contact_tied_to_a_person_cannot_be_removed(
    world: World,
) -> None:
    """A person keeps their contact while they are around."""
    contact = await create_contact(world, "ada@example.com")
    async with world.uow() as uow:
        await uow.get(ContactLinkRepository).upsert(
            ContactLink.new_contact_link(
                world.domain_context(),
                await contact_domain_ref_id(world),
                EntityLink.std(NamedEntityTag.PERSON.value, EntityId("1")),
                [contact.ref_id],
            )
        )

    with pytest.raises(ContactInSignificantUseError):
        await world.execute(
            ContactRemoveUseCase, ContactRemoveArgs(ref_id=contact.ref_id)
        )


async def test_an_entity_without_the_contact_keeps_its_own(world: World) -> None:
    """Its link is left as it is."""
    linked, other = await a_chore(world), await a_chore(world)
    await world.execute(
        ContactLinkUpsertUseCase,
        ContactLinkUpsertArgs(owner=linked, contact_names={ContactName("Ada")}),
    )
    other_link = (
        await world.execute(
            ContactLinkUpsertUseCase,
            ContactLinkUpsertArgs(owner=other, contact_names={ContactName("Grace")}),
        )
    ).contact_link
    async with world.uow() as uow:
        contacts = await uow.get_for(Contact).find_all_generic(
            parent_ref_id=None, allow_archived=False
        )
    ada = next(contact for contact in contacts if str(contact.name) == "Ada")

    await world.execute(ContactRemoveUseCase, ContactRemoveArgs(ref_id=ada.ref_id))

    async with world.uow() as uow:
        other_after = await uow.get(ContactLinkRepository).load_optional_for_owner(
            other
        )
    assert other_after is not None
    assert other_after.contacts_ref_ids == other_link.contacts_ref_ids
