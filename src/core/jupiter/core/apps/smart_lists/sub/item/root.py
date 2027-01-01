"""A smart list item."""

from jupiter.core.apps.smart_lists.sub.item.name import SmartListItemName
from jupiter.core.common.sub.contacts.sub.link.root import ContactLink
from jupiter.core.common.sub.locations.sub.link.root import LocationLink
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.publish.sub.entity.root import PublishEntity
from jupiter.core.common.sub.tags.sub.link.root import TagLink
from jupiter.core.common.url import URL
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    IsEntityLinkStd,
    LeafEntity,
    OwnsAtMostOne,
    ParentLink,
    create_entity_action,
    entity,
    update_entity_action,
)
from jupiter.framework.update_action import UpdateAction


@entity("SmartList")
class SmartListItem(LeafEntity):
    """A smart list item."""

    smart_list: ParentLink
    name: SmartListItemName
    is_done: bool
    url: URL | None
    completed_time: Timestamp | None

    tag_link = OwnsAtMostOne(
        TagLink,
        owner=IsEntityLinkStd(NamedEntityTag.SMART_LIST_ITEM.value),
    )
    contact_link = OwnsAtMostOne(
        ContactLink,
        owner=IsEntityLinkStd(NamedEntityTag.SMART_LIST_ITEM.value),
    )
    location_link = OwnsAtMostOne(
        LocationLink,
        owner=IsEntityLinkStd(NamedEntityTag.SMART_LIST_ITEM.value),
    )
    note = OwnsAtMostOne(
        Note, owner=IsEntityLinkStd(NamedEntityTag.SMART_LIST_ITEM.value)
    )
    publish_entity = OwnsAtMostOne(
        PublishEntity, owner=IsEntityLinkStd(NamedEntityTag.SMART_LIST_ITEM.value)
    )

    @staticmethod
    @create_entity_action
    def new_smart_list_item(
        ctx: DomainContext,
        smart_list_ref_id: EntityId,
        name: SmartListItemName,
        is_done: bool,
        url: URL | None,
    ) -> "SmartListItem":
        """Create a smart list item."""
        return SmartListItem._create(
            ctx,
            smart_list=ParentLink(smart_list_ref_id),
            name=name,
            is_done=is_done,
            url=url,
            completed_time=ctx.action_timestamp if is_done else None,
        )

    @update_entity_action
    def update(
        self,
        ctx: DomainContext,
        name: UpdateAction[SmartListItemName],
        is_done: UpdateAction[bool],
        url: UpdateAction[URL | None],
    ) -> "SmartListItem":
        """Update the smart list item."""
        new_is_done = is_done.or_else(self.is_done)
        return self._new_version(
            ctx,
            name=name.or_else(self.name),
            is_done=new_is_done,
            url=url.or_else(self.url),
            completed_time=(
                (self.completed_time or ctx.action_timestamp) if new_is_done else None
            ),
        )
