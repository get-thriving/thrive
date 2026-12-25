"""The tags of many entities at once, for the use cases that list them."""

from typing import cast

from jupiter.core.common.sub.tags.sub.link.root import TagLink, TagLinkRepository
from jupiter.core.common.sub.tags.sub.tag.root import Tag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.repository import DomainUnitOfWork


async def load_tags_of(
    uow: DomainUnitOfWork, owners: list[EntityLink]
) -> tuple[dict[EntityId, TagLink], dict[EntityId, Tag]]:
    """The tag link of each owner that has one, by the owner's id, and its tags by id.

    A tag the link names that is archived is not among the tags.
    """
    tag_links = await uow.get(TagLinkRepository).find_all_generic(
        allow_archived=False,
        owner=owners,
    )
    tag_links_by_owner_ref_id = {
        cast(EntityId, tl.owner.ref_id): tl for tl in tag_links
    }
    tag_ref_ids = {ref_id for tl in tag_links for ref_id in tl.ref_ids}
    if not tag_ref_ids:
        return tag_links_by_owner_ref_id, {}
    tags = await uow.get_for(Tag).find_all_generic(
        allow_archived=False,
        ref_id=list(tag_ref_ids),
    )
    return tag_links_by_owner_ref_id, {tag.ref_id: tag for tag in tags}
