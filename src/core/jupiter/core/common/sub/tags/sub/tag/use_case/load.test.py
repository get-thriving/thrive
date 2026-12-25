"""Tests for loading a tag."""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.tags.sub.tag.name import TagName
from jupiter.core.common.sub.tags.sub.tag.root import Tag
from jupiter.core.common.sub.tags.sub.tag.use_case.load import (
    TagLoadArgs,
    TagLoadUseCase,
)
from jupiter.core.common.sub.tags.testing.builders import create_tag
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_loads_a_tag(world: World) -> None:
    """By its id."""
    tag = await create_tag(world, "home")

    result = await world.execute(TagLoadUseCase, TagLoadArgs(tag.ref_id, None))

    assert result.tag.name == TagName("home")


async def test_loads_an_archived_tag_only_when_asked(world: World) -> None:
    """Archived tags are hidden by default."""
    tag = await create_tag(world, "home")
    async with world.uow() as uow:
        await uow.get_for(Tag).save(
            tag.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    with pytest.raises(EntityNotFoundError):
        await world.execute(TagLoadUseCase, TagLoadArgs(tag.ref_id, None))
    result = await world.execute(TagLoadUseCase, TagLoadArgs(tag.ref_id, True))
    assert result.tag.archived


async def test_another_user_cannot_load_it(world: World) -> None:
    """A tag belongs to its workspace."""
    tag = await create_tag(world, "home")
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TagLoadUseCase, TagLoadArgs(tag.ref_id, None), as_user=other_user
        )
