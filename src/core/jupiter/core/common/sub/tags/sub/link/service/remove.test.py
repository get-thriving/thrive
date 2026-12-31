"""Tests for removing the tags of an entity."""

from jupiter.core.common.sub.tags.sub.link.root import TagLinkRepository
from jupiter.core.common.sub.tags.sub.link.service.remove import TagLinkRemoveService
from jupiter.core.common.sub.tags.sub.link.use_case.upsert import (
    TagLinkUpsertArgs,
    TagLinkUpsertUseCase,
)
from jupiter.core.common.sub.tags.sub.tag.name import TagName
from jupiter.core.common.sub.tags.sub.tag.root import Tag
from jupiter.core.common.sub.tags.testing.builders import a_chore, tag_domain_ref_id
from jupiter.core.testing.world import World


async def test_removes_the_link_and_keeps_the_tags(world: World) -> None:
    """The tags are the workspace's, the link was the entity's."""
    chore = await a_chore(world)
    await world.execute(
        TagLinkUpsertUseCase,
        TagLinkUpsertArgs(owner=chore, tag_names={TagName("home")}),
    )

    async with world.uow() as uow:
        await TagLinkRemoveService().remove_for_entity(
            world.domain_context(), uow, chore
        )
        link = await uow.get(TagLinkRepository).load_optional_for_owner(chore)
        tags = await uow.get_for(Tag).find_all(await tag_domain_ref_id(world))

    assert link is None
    assert [str(tag.name) for tag in tags] == ["home"]


async def test_does_nothing_for_an_owner_with_no_tags(world: World) -> None:
    """There is nothing to remove."""
    chore = await a_chore(world)

    async with world.uow() as uow:
        await TagLinkRemoveService().remove_for_entity(
            world.domain_context(), uow, chore
        )
        link = await uow.get(TagLinkRepository).load_optional_for_owner(chore)

    assert link is None
