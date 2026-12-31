"""Builders for tags and the links to them, in a `World`."""

from jupiter.core.apps.chores.testing.builders import chore_create_args
from jupiter.core.apps.chores.use_case.create import ChoreCreateUseCase
from jupiter.core.common.sub.tags.root import TagDomain
from jupiter.core.common.sub.tags.sub.tag.name import TagName
from jupiter.core.common.sub.tags.sub.tag.root import Tag
from jupiter.core.common.sub.tags.sub.tag.use_case.create import (
    TagCreateArgs,
    TagCreateUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


async def create_tag(
    world: World, name: str = "home", *, as_user: EntityId | None = None
) -> Tag:
    """A tag, made the way the WebUI makes one."""
    result = await world.execute(
        TagCreateUseCase, TagCreateArgs(name=TagName(name)), as_user=as_user
    )
    return result.new_tag


async def a_chore(world: World, *, as_user: EntityId | None = None) -> EntityLink:
    """The link to a new chore, something tags can be put on."""
    result = await world.execute(
        ChoreCreateUseCase, chore_create_args(), as_user=as_user
    )
    return EntityLink.std(NamedEntityTag.CHORE.value, result.new_chore.ref_id)


async def tag_domain_ref_id(world: World) -> EntityId:
    """The id of the tags of the world's workspace."""
    async with world.uow() as uow:
        domain = await uow.get_for(TagDomain).load_by_parent(world.workspace_ref_id)
    return domain.ref_id
