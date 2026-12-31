"""Tests for archiving a tag."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.tags.sub.link.root import TagLinkRepository
from jupiter.core.common.sub.tags.sub.link.use_case.upsert import (
    TagLinkUpsertArgs,
    TagLinkUpsertUseCase,
)
from jupiter.core.common.sub.tags.sub.tag.name import TagName
from jupiter.core.common.sub.tags.sub.tag.root import Tag
from jupiter.core.common.sub.tags.sub.tag.use_case.archive import (
    TagArchiveArgs,
    TagArchiveUseCase,
)
from jupiter.core.common.sub.tags.testing.builders import a_chore, create_tag
from jupiter.core.testing.world import World


async def test_takes_the_tag_off_the_entities_it_is_on(world: World) -> None:
    """The other tags stay."""
    chore = await a_chore(world)
    link = (
        await world.execute(
            TagLinkUpsertUseCase,
            TagLinkUpsertArgs(
                owner=chore, tag_names={TagName("home"), TagName("weekly")}
            ),
        )
    ).tag_link
    async with world.uow() as uow:
        tags = await uow.get_for(Tag).find_all_generic(
            parent_ref_id=None, allow_archived=False, ref_id=link.ref_ids
        )
    home = next(tag for tag in tags if str(tag.name) == "home")
    weekly = next(tag for tag in tags if str(tag.name) == "weekly")

    await world.execute(TagArchiveUseCase, TagArchiveArgs(ref_id=home.ref_id))

    async with world.uow() as uow:
        link_after = await uow.get(TagLinkRepository).load_optional_for_owner(chore)
        home_after = await uow.get_for(Tag).load_optional_by_id(
            home.ref_id, allow_archived=True
        )
    assert link_after is not None
    assert link_after.ref_ids == [weekly.ref_id]
    assert home_after is not None
    assert home_after.archived


async def test_another_user_cannot_archive_it(world: World) -> None:
    """A tag belongs to its workspace."""
    tag = await create_tag(world, "home")
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TagArchiveUseCase, TagArchiveArgs(ref_id=tag.ref_id), as_user=other_user
        )


async def test_an_entity_without_the_tag_keeps_its_own(world: World) -> None:
    """Its link is left as it is."""
    tagged, other = await a_chore(world), await a_chore(world)
    await world.execute(
        TagLinkUpsertUseCase,
        TagLinkUpsertArgs(owner=tagged, tag_names={TagName("home")}),
    )
    other_link = (
        await world.execute(
            TagLinkUpsertUseCase,
            TagLinkUpsertArgs(owner=other, tag_names={TagName("work")}),
        )
    ).tag_link
    async with world.uow() as uow:
        tags = await uow.get_for(Tag).find_all_generic(
            parent_ref_id=None, allow_archived=False
        )
    home = next(tag for tag in tags if str(tag.name) == "home")

    await world.execute(TagArchiveUseCase, TagArchiveArgs(ref_id=home.ref_id))

    async with world.uow() as uow:
        other_after = await uow.get(TagLinkRepository).load_optional_for_owner(other)
    assert other_after is not None
    assert other_after.ref_ids == other_link.ref_ids
