"""Tests for archiving the contacts of an entity."""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.link.root import ContactLinkRepository
from jupiter.core.common.sub.contacts.sub.link.service.archive import (
    ContactLinkArchiveService,
)
from jupiter.core.common.sub.contacts.sub.link.use_case.upsert import (
    ContactLinkUpsertArgs,
    ContactLinkUpsertUseCase,
)
from jupiter.core.common.sub.contacts.testing.builders import a_chore
from jupiter.core.testing.world import World


async def test_archives_the_link_of_the_owner(world: World) -> None:
    """With the reason given."""
    chore = await a_chore(world)
    await world.execute(
        ContactLinkUpsertUseCase,
        ContactLinkUpsertArgs(owner=chore, contact_names={ContactName("home")}),
    )

    async with world.uow() as uow:
        await ContactLinkArchiveService().archive_for_entity(
            world.domain_context(), uow, chore, JupiterArchivalReason.USER
        )
        link = await uow.get(ContactLinkRepository).load_optional_for_owner(chore)

    assert link is not None
    assert link.archived
    assert link.get_archival_reason(JupiterArchivalReason) == JupiterArchivalReason.USER


async def test_does_nothing_for_an_owner_with_no_contacts(world: World) -> None:
    """There is nothing to archive."""
    chore = await a_chore(world)

    async with world.uow() as uow:
        await ContactLinkArchiveService().archive_for_entity(
            world.domain_context(), uow, chore, JupiterArchivalReason.USER
        )
        link = await uow.get(ContactLinkRepository).load_optional_for_owner(chore)

    assert link is None


async def test_leaves_an_archived_link_as_it_was(world: World) -> None:
    """The first reason stays."""
    chore = await a_chore(world)
    await world.execute(
        ContactLinkUpsertUseCase,
        ContactLinkUpsertArgs(owner=chore, contact_names={ContactName("home")}),
    )
    async with world.uow() as uow:
        await ContactLinkArchiveService().archive_for_entity(
            world.domain_context(), uow, chore, JupiterArchivalReason.USER
        )

    async with world.uow() as uow:
        await ContactLinkArchiveService().archive_for_entity(
            world.domain_context(), uow, chore, JupiterArchivalReason.GC
        )
        link = await uow.get(ContactLinkRepository).load_optional_for_owner(chore)

    assert link is not None
    assert link.get_archival_reason(JupiterArchivalReason) == JupiterArchivalReason.USER
