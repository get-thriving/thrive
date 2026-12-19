"""What every repository of contacts does, on each backend. See ADR 0027.

The repositories of SQLite and of Postgres are the same but for their SQL, so
their tests share these checks, each on a `World` of its own backend.
"""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.contact.root import Contact, ContactRepository
from jupiter.core.common.sub.contacts.sub.link.root import (
    ContactLink,
    ContactLinkRepository,
)
from jupiter.core.common.sub.contacts.testing.builders import contact_domain_ref_id
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


async def repositories_are(
    world: World, contact_repository: type, contact_link_repository: type
) -> None:
    """The storage hands out the repositories of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(ContactRepository), contact_repository)
        assert isinstance(uow.get(ContactLinkRepository), contact_link_repository)


async def upserting_a_contact_twice_keeps_one(world: World) -> None:
    """A contact is keyed by its name in the workspace."""
    domain_ref_id = await contact_domain_ref_id(world)
    ctx = world.domain_context()

    async with world.uow() as uow:
        first = await uow.get(ContactRepository).upsert(
            Contact.new_contact(ctx, domain_ref_id, ContactName("home"))
        )
        second = await uow.get(ContactRepository).upsert(
            Contact.new_contact(ctx, domain_ref_id, ContactName("home"))
        )
        other = await uow.get(ContactRepository).upsert(
            Contact.new_contact(ctx, domain_ref_id, ContactName("work"))
        )
        contacts = await uow.get_for(Contact).find_all(domain_ref_id)

    assert first.ref_id == second.ref_id
    # The second upsert is a new version of the row, not a new row at version 1.
    assert (first.version, second.version, other.version) == (1, 2, 1)
    assert other.ref_id != first.ref_id
    assert sorted(str(contact.name) for contact in contacts) == ["home", "work"]


async def upserting_an_archived_contact_brings_it_back(world: World) -> None:
    """Naming a contact with the name of an archived contact uses it again."""
    domain_ref_id = await contact_domain_ref_id(world)
    ctx = world.domain_context()
    async with world.uow() as uow:
        contact = await uow.get(ContactRepository).upsert(
            Contact.new_contact(ctx, domain_ref_id, ContactName("home"))
        )
        await uow.get_for(Contact).save(
            contact.mark_archived(ctx, JupiterArchivalReason.USER)
        )

    async with world.uow() as uow:
        again = await uow.get(ContactRepository).upsert(
            Contact.new_contact(ctx, domain_ref_id, ContactName("home"))
        )
        stored = await uow.get_for(Contact).load_by_id(again.ref_id)

    assert again.ref_id == contact.ref_id
    assert again.version == stored.version == 3
    assert not stored.archived


async def a_contact_link_is_keyed_by_its_owner(world: World) -> None:
    """Upserting the link of an owner again changes its contacts."""
    domain_ref_id = await contact_domain_ref_id(world)
    ctx = world.domain_context()
    owner = EntityLink.std(NamedEntityTag.CHORE.value, EntityId("1"))

    async with world.uow() as uow:
        assert (
            await uow.get(ContactLinkRepository).load_optional_for_owner(owner) is None
        )
        first = await uow.get(ContactLinkRepository).upsert(
            ContactLink.new_contact_link(ctx, domain_ref_id, owner, [EntityId("10")])
        )
        second = await uow.get(ContactLinkRepository).upsert(
            ContactLink.new_contact_link(
                ctx, domain_ref_id, owner, [EntityId("11"), EntityId("12")]
            )
        )
        loaded = await uow.get(ContactLinkRepository).load_optional_for_owner(owner)
        other = await uow.get(ContactLinkRepository).load_optional_for_owner(
            EntityLink.std(NamedEntityTag.CHORE.value, EntityId("2"))
        )

    assert first.ref_id == second.ref_id
    assert (first.version, second.version) == (1, 2)
    assert loaded is not None
    assert loaded.ref_id == first.ref_id
    assert loaded.version == 2
    assert loaded.contacts_ref_ids == [EntityId("11"), EntityId("12")]
    assert other is None


async def a_contact_is_found_by_its_name(world: World) -> None:
    """In its domain, and only there."""
    domain_ref_id = await contact_domain_ref_id(world)
    async with world.uow() as uow:
        contact = await uow.get(ContactRepository).upsert(
            Contact.new_contact(
                world.domain_context(), domain_ref_id, ContactName("home")
            )
        )
        found = await uow.get(ContactRepository).get_by_name(
            domain_ref_id, ContactName("home")
        )
        with pytest.raises(ValueError, match="Could not find contact"):
            await uow.get(ContactRepository).get_by_name(
                domain_ref_id, ContactName("work")
            )

    assert found.ref_id == contact.ref_id
