"""Builders for contacts and the links to them, in a `World`."""

from jupiter.core.apps.chores.testing.builders import chore_create_args
from jupiter.core.apps.chores.use_case.create import ChoreCreateUseCase
from jupiter.core.common.sub.contacts.root import ContactDomain
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.common.sub.contacts.sub.contact.use_case.create import (
    ContactCreateArgs,
    ContactCreateUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


async def create_contact(
    world: World, name: str = "home", *, as_user: EntityId | None = None
) -> Contact:
    """A contact, made the way the WebUI makes one."""
    result = await world.execute(
        ContactCreateUseCase, ContactCreateArgs(name=ContactName(name)), as_user=as_user
    )
    return result.new_contact


async def a_chore(world: World, *, as_user: EntityId | None = None) -> EntityLink:
    """The link to a new chore, something contacts can be put on."""
    result = await world.execute(
        ChoreCreateUseCase, chore_create_args(), as_user=as_user
    )
    return EntityLink.std(NamedEntityTag.CHORE.value, result.new_chore.ref_id)


async def contact_domain_ref_id(world: World) -> EntityId:
    """The id of the contacts of the world's workspace."""
    async with world.uow() as uow:
        domain = await uow.get_for(ContactDomain).load_by_parent(world.workspace_ref_id)
    return domain.ref_id
