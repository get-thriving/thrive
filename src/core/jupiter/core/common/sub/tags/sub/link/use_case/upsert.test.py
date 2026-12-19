"""Tests for putting tags on an entity."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.tags.sub.link.use_case.upsert import (
    TagLinkUpsertArgs,
    TagLinkUpsertUseCase,
)
from jupiter.core.common.sub.tags.sub.tag.name import TagName
from jupiter.core.common.sub.tags.sub.tag.root import Tag
from jupiter.core.common.sub.tags.testing.builders import (
    a_chore,
    create_tag,
    tag_domain_ref_id,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError


async def _tag(world: World, owner: EntityLink, *names: str) -> list[str]:
    result = await world.execute(
        TagLinkUpsertUseCase,
        TagLinkUpsertArgs(owner=owner, tag_names={TagName(name) for name in names}),
    )
    async with world.uow() as uow:
        tags = await uow.get_for(Tag).find_all_generic(
            parent_ref_id=None, allow_archived=False, ref_id=result.tag_link.ref_ids
        )
    return sorted(str(tag.name) for tag in tags)


async def test_tags_an_entity_making_the_tags_it_needs(world: World) -> None:
    """A name with no tag yet gets one."""
    chore = await a_chore(world)

    assert await _tag(world, chore, "home", "weekly") == ["home", "weekly"]


async def test_reuses_the_tags_that_exist(world: World) -> None:
    """A name is one tag in the workspace."""
    home = await create_tag(world, "home")
    chore = await a_chore(world)

    result = await world.execute(
        TagLinkUpsertUseCase,
        TagLinkUpsertArgs(owner=chore, tag_names={TagName("home")}),
    )

    assert result.tag_link.ref_ids == [home.ref_id]
    async with world.uow() as uow:
        tags = await uow.get_for(Tag).find_all(await tag_domain_ref_id(world))
    assert len(tags) == 1


async def test_tagging_again_replaces_the_tags(world: World) -> None:
    """The link is the tags the entity has now."""
    chore = await a_chore(world)
    await _tag(world, chore, "home", "weekly")

    assert await _tag(world, chore, "garden") == ["garden"]


async def test_an_entity_that_cannot_be_tagged_is_refused(world: World) -> None:
    """Only the kinds of entities tags make sense for."""
    with pytest.raises(InputValidationError):
        await world.execute(
            TagLinkUpsertUseCase,
            TagLinkUpsertArgs(
                owner=EntityLink.std(NamedEntityTag.EMAIL_TASK.value, EntityId("1")),
                tag_names={TagName("home")},
            ),
        )


async def test_another_user_cannot_tag_the_users_entities(world: World) -> None:
    """Tags are a namespace of one workspace."""
    chore = await a_chore(world)
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TagLinkUpsertUseCase,
            TagLinkUpsertArgs(owner=chore, tag_names={TagName("mine")}),
            as_user=other_user,
        )
