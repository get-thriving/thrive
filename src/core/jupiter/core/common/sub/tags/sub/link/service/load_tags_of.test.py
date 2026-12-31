"""Tests for loading the tags of many entities at once."""

from jupiter.core.common.sub.tags.sub.link.service.load_tags_of import load_tags_of
from jupiter.core.common.sub.tags.sub.link.use_case.upsert import (
    TagLinkUpsertArgs,
    TagLinkUpsertUseCase,
)
from jupiter.core.common.sub.tags.sub.tag.name import TagName
from jupiter.core.common.sub.tags.sub.tag.root import Tag
from jupiter.core.common.sub.tags.testing.builders import a_chore
from jupiter.core.testing.world import World


async def test_each_owner_has_its_link_and_its_tags_are_given(
    world: World,
) -> None:
    """An owner with no tags has no link."""
    tagged, untagged = await a_chore(world), await a_chore(world)
    await world.execute(
        TagLinkUpsertUseCase,
        TagLinkUpsertArgs(owner=tagged, tag_names={TagName("home"), TagName("work")}),
    )
    async with world.uow() as uow:
        tags = await uow.get_for(Tag).find_all_generic(
            parent_ref_id=None, allow_archived=False
        )

    async with world.uow() as uow:
        links, tags_by_ref_id = await load_tags_of(uow, [tagged, untagged])

    assert set(links) == {tagged.ref_id}
    assert set(links[tagged.ref_id].ref_ids) == {tag.ref_id for tag in tags}
    assert tags_by_ref_id == {tag.ref_id: tag for tag in tags}


async def test_owners_with_no_tags_have_none(world: World) -> None:
    """No tags are looked for."""
    chore = await a_chore(world)

    async with world.uow() as uow:
        assert await load_tags_of(uow, [chore]) == ({}, {})
        assert await load_tags_of(uow, []) == ({}, {})
