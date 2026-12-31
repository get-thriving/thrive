"""Tests for making a tag."""

from jupiter.core.common.sub.tags.sub.tag.name import TagName
from jupiter.core.common.sub.tags.sub.tag.root import Tag
from jupiter.core.common.sub.tags.testing.builders import create_tag, tag_domain_ref_id
from jupiter.core.testing.world import World


async def test_makes_a_tag_in_the_workspace(world: World) -> None:
    """Under the tags of the user's workspace."""
    tag = await create_tag(world, "home")

    async with world.uow() as uow:
        stored = await uow.get_for(Tag).load_by_id(tag.ref_id)
    assert stored.name == TagName("home")
    assert stored.tag_domain.ref_id == await tag_domain_ref_id(world)
