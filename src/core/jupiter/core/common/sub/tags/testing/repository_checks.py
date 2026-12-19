"""What every repository of tags does, on each backend. See ADR 0027.

The repositories of SQLite and of Postgres are the same but for their SQL, so
their tests share these checks, each on a `World` of its own backend.
"""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.tags.sub.link.root import TagLink, TagLinkRepository
from jupiter.core.common.sub.tags.sub.tag.name import TagName
from jupiter.core.common.sub.tags.sub.tag.root import Tag, TagRepository
from jupiter.core.common.sub.tags.testing.builders import tag_domain_ref_id
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


async def repositories_are(
    world: World, tag_repository: type, tag_link_repository: type
) -> None:
    """The storage hands out the repositories of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(TagRepository), tag_repository)
        assert isinstance(uow.get(TagLinkRepository), tag_link_repository)


async def upserting_a_tag_twice_keeps_one(world: World) -> None:
    """A tag is keyed by its name in the workspace."""
    domain_ref_id = await tag_domain_ref_id(world)
    ctx = world.domain_context()

    async with world.uow() as uow:
        first = await uow.get(TagRepository).upsert(
            Tag.new_tag(ctx, domain_ref_id, TagName("home"))
        )
        second = await uow.get(TagRepository).upsert(
            Tag.new_tag(ctx, domain_ref_id, TagName("home"))
        )
        other = await uow.get(TagRepository).upsert(
            Tag.new_tag(ctx, domain_ref_id, TagName("work"))
        )
        tags = await uow.get_for(Tag).find_all(domain_ref_id)

    assert first.ref_id == second.ref_id
    # The second upsert is a new version of the row, not a new row at version 1.
    assert (first.version, second.version, other.version) == (1, 2, 1)
    assert [event.entity_version for event in second.events] == [2]
    assert other.ref_id != first.ref_id
    assert sorted(str(tag.name) for tag in tags) == ["home", "work"]


async def upserting_an_archived_tag_brings_it_back(world: World) -> None:
    """Tagging with the name of an archived tag uses it again."""
    domain_ref_id = await tag_domain_ref_id(world)
    ctx = world.domain_context()
    async with world.uow() as uow:
        tag = await uow.get(TagRepository).upsert(
            Tag.new_tag(ctx, domain_ref_id, TagName("home"))
        )
        await uow.get_for(Tag).save(tag.mark_archived(ctx, JupiterArchivalReason.USER))

    async with world.uow() as uow:
        again = await uow.get(TagRepository).upsert(
            Tag.new_tag(ctx, domain_ref_id, TagName("home"))
        )
        stored = await uow.get_for(Tag).load_by_id(again.ref_id)

    assert again.ref_id == tag.ref_id
    assert again.version == stored.version == 3
    assert not stored.archived


async def a_tag_link_is_keyed_by_its_owner(world: World) -> None:
    """Upserting the link of an owner again changes its tags."""
    domain_ref_id = await tag_domain_ref_id(world)
    ctx = world.domain_context()
    owner = EntityLink.std(NamedEntityTag.CHORE.value, EntityId("1"))

    async with world.uow() as uow:
        assert await uow.get(TagLinkRepository).load_optional_for_owner(owner) is None
        first = await uow.get(TagLinkRepository).upsert(
            TagLink.new_tag_link(ctx, domain_ref_id, owner, [EntityId("10")])
        )
        second = await uow.get(TagLinkRepository).upsert(
            TagLink.new_tag_link(
                ctx, domain_ref_id, owner, [EntityId("11"), EntityId("12")]
            )
        )
        loaded = await uow.get(TagLinkRepository).load_optional_for_owner(owner)
        other = await uow.get(TagLinkRepository).load_optional_for_owner(
            EntityLink.std(NamedEntityTag.CHORE.value, EntityId("2"))
        )

    assert first.ref_id == second.ref_id
    assert (first.version, second.version) == (1, 2)
    assert loaded is not None
    assert loaded.ref_id == first.ref_id
    assert loaded.version == 2
    assert loaded.ref_ids == [EntityId("11"), EntityId("12")]
    assert other is None
