"""Tests for renaming a tag."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.tags.sub.tag.name import TagName
from jupiter.core.common.sub.tags.sub.tag.use_case.update import (
    TagUpdateArgs,
    TagUpdateUseCase,
)
from jupiter.core.common.sub.tags.testing.builders import create_tag
from jupiter.core.testing.world import World
from jupiter.framework.update_action import UpdateAction


async def test_renames_the_tag(world: World) -> None:
    """By its id."""
    tag = await create_tag(world, "home")

    result = await world.execute(
        TagUpdateUseCase,
        TagUpdateArgs(ref_id=tag.ref_id, name=UpdateAction.change_to(TagName("house"))),
    )

    assert result.updated_tag.name == TagName("house")


async def test_another_user_cannot_rename_it(world: World) -> None:
    """A tag belongs to its workspace."""
    tag = await create_tag(world, "home")
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TagUpdateUseCase,
            TagUpdateArgs(ref_id=tag.ref_id, name=UpdateAction.change_to(TagName("x"))),
            as_user=other_user,
        )
