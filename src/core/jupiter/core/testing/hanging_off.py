"""What hangs off an entity: tags, contacts, location, note, inbox tasks, publishing.

Many kinds of entity own these the same way, through a link to themselves, so
one pair of helpers serves them all: `dress_up` hangs them off an entity, and
`what_hangs_off` says which are there and whether each is archived.
"""

from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.link.root import ContactLink
from jupiter.core.common.sub.contacts.sub.link.use_case.upsert import (
    ContactLinkUpsertArgs,
    ContactLinkUpsertUseCase,
)
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.locations.sub.link.root import LocationLink
from jupiter.core.common.sub.locations.sub.link.use_case.upsert import (
    LocationLinkUpsertArgs,
    LocationLinkUpsertUseCase,
)
from jupiter.core.common.sub.locations.testing.builders import create_location
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.notes.testing.builders import create_note
from jupiter.core.common.sub.publish.sub.entity.root import PublishEntity
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.common.sub.tags.sub.link.root import TagLink
from jupiter.core.common.sub.tags.sub.link.use_case.upsert import (
    TagLinkUpsertArgs,
    TagLinkUpsertUseCase,
)
from jupiter.core.common.sub.tags.sub.tag.name import TagName
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


async def dress_up(
    world: World,
    owner: EntityLink,
    *,
    contact: bool = True,
    location: bool = True,
    note: bool = True,
    publish: bool = False,
    as_user: EntityId | None = None,
) -> None:
    """Hang the tag "home", the contact Grace, Big Ben and a note off an entity.

    Not every kind of entity takes all of them: leave out those it does not.
    With `publish`, it is also published, live.
    """
    await world.execute(
        TagLinkUpsertUseCase,
        TagLinkUpsertArgs(owner=owner, tag_names={TagName("home")}),
        as_user=as_user,
    )
    if contact:
        await world.execute(
            ContactLinkUpsertUseCase,
            ContactLinkUpsertArgs(owner=owner, contact_names={ContactName("Grace")}),
            as_user=as_user,
        )
    if location:
        big_ben = await create_location(world, as_user=as_user)
        await world.execute(
            LocationLinkUpsertUseCase,
            LocationLinkUpsertArgs(owner=owner, locations_ref_ids=[big_ben.ref_id]),
            as_user=as_user,
        )
    if note:
        await create_note(world, owner, as_user=as_user)
    if publish:
        await publish_entity(world, owner, activate=True, as_user=as_user)


async def what_hangs_off(world: World, owner: EntityLink) -> dict[str, list[bool]]:
    """Whether each thing an entity owns is archived, by kind, removed ones left out."""
    async with world.uow() as uow:
        return {
            "inbox_tasks": [
                it.archived
                for it in await uow.get_for(InboxTask).find_all_generic(
                    allow_archived=True, owner=owner
                )
            ],
            "notes": [
                it.archived
                for it in await uow.get_for(Note).find_all_generic(
                    allow_archived=True, owner=owner
                )
            ],
            "tag_links": [
                it.archived
                for it in await uow.get_for(TagLink).find_all_generic(
                    allow_archived=True, owner=owner
                )
            ],
            "contact_links": [
                it.archived
                for it in await uow.get_for(ContactLink).find_all_generic(
                    allow_archived=True, owner=owner
                )
            ],
            "location_links": [
                it.archived
                for it in await uow.get_for(LocationLink).find_all_generic(
                    allow_archived=True, owner=owner
                )
            ],
            "publish_entities": [
                it.archived
                for it in await uow.get_for(PublishEntity).find_all_generic(
                    allow_archived=True, owner=owner
                )
            ],
        }
