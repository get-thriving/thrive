"""Tests for finding the tags of a workspace."""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.tags.sub.tag.root import Tag
from jupiter.core.common.sub.tags.sub.tag.use_case.find import (
    TagFindArgs,
    TagFindUseCase,
)
from jupiter.core.common.sub.tags.testing.builders import create_tag
from jupiter.core.testing.world import World


async def _names(world: World, args: TagFindArgs) -> list[str]:
    result = await world.execute(TagFindUseCase, args)
    return sorted(str(tag.name) for tag in result.tags)


async def test_finds_the_tags_not_archived(world: World) -> None:
    """Unless asked for the archived ones too."""
    await create_tag(world, "home")
    work = await create_tag(world, "work")
    async with world.uow() as uow:
        await uow.get_for(Tag).save(
            work.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    assert await _names(world, TagFindArgs(None, None)) == ["home"]
    assert await _names(world, TagFindArgs(True, None)) == ["home", "work"]


async def test_finds_only_the_tags_asked_for(world: World) -> None:
    """By their ids."""
    home = await create_tag(world, "home")
    await create_tag(world, "work")

    assert await _names(world, TagFindArgs(None, [home.ref_id])) == ["home"]


async def test_finds_only_the_tags_of_the_users_workspace(world: World) -> None:
    """Not another user's."""
    await create_tag(world, "home")
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    await create_tag(world, "bobs", as_user=other_user)

    assert await _names(world, TagFindArgs(None, None)) == ["home"]
