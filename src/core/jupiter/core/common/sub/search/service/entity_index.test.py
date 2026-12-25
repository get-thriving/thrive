"""Tests for indexing one entity for search, and taking it out."""

import pytest
from jupiter.core.common.sub.search.entity_indexing_record import (
    SearchEntityIndexingRecord,
)
from jupiter.core.common.sub.search.service.entity_index import (
    ENTITY_TYPES_SKIPPED_BY_SEARCH_INDEXER,
    INDEX_METHOD_VERSION,
)
from jupiter.core.common.sub.search.testing.builders import (
    a_linked_chore,
    entity_index_service,
    names_in,
    search_domain_ref_id,
    search_for,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World, concept_registry
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.entity import CrownEntity, StubEntity

_BOB = EntityId("202")


async def _record(world: World, ref_id: EntityId) -> SearchEntityIndexingRecord | None:
    engine = world.ports.search_indexing_storage_engine
    async with engine.get_unit_of_work() as uow:
        return await uow.search_entity_indexing_record_repository.load_optional(
            await search_domain_ref_id(world), "Chore", ref_id
        )


async def _index(world: World, ref_id: EntityId, visible_to: list[EntityId]) -> str:
    return await entity_index_service(world).index(
        world.workspace_ref_id,
        await search_domain_ref_id(world),
        "Chore",
        ref_id,
        visible_to,
    )


async def test_an_entity_is_indexed_with_its_note_and_links(world: World) -> None:
    """And where it is in the index is recorded, at the time it was indexed."""
    books = await a_linked_chore(world)
    world.time.advance(minutes=5)

    object_id = await _index(world, books.chore.ref_id, [world.user_ref_id])

    assert names_in(await search_for(world, "Books")) == ["Books"]
    assert names_in(await search_for(world, "Herbert")) == ["Books"]
    assert names_in(await search_for(world, "Big Ben")) == ["Books"]
    assert names_in(
        await search_for(
            world,
            "Books",
            tag_ref_ids=[books.tag_ref_id],
            contact_ref_ids=[books.contact_ref_id],
            location_ref_ids=[books.location_ref_id],
        )
    ) == ["Books"]
    record = await _record(world, books.chore.ref_id)
    assert record is not None
    assert (
        record.object_id,
        record.index_method_version,
        record.created_time,
    ) == (object_id, INDEX_METHOD_VERSION, world.time.get_current_time())


@pytest.mark.parametrize("entity_type", sorted(ENTITY_TYPES_SKIPPED_BY_SEARCH_INDEXER))
async def test_some_kinds_of_entity_are_never_indexed(
    world: World, entity_type: str
) -> None:
    """Whether they exist or not."""
    service = entity_index_service(world)
    domain_ref_id = await search_domain_ref_id(world)

    object_id = await service.index(
        world.workspace_ref_id, domain_ref_id, entity_type, EntityId("1"), []
    )
    await service.update_visible_to(
        world.workspace_ref_id, domain_ref_id, entity_type, EntityId("1"), []
    )

    assert object_id == ""


def test_every_named_entity_can_be_indexed() -> None:
    """Each is a crown or a stub entity, as the search index takes."""
    registry = concept_registry()
    for tag in NamedEntityTag:
        if tag is NamedEntityTag.OTHER:
            continue
        entity_cls = registry.get_entity_by_name(tag.value)
        assert issubclass(entity_cls, (CrownEntity, StubEntity)), tag


async def test_only_named_entities_are_indexed(world: World) -> None:
    """The search domain is an entity, but not one to search for."""
    domain_ref_id = await search_domain_ref_id(world)

    with pytest.raises(ValueError, match="not a known named entity tag"):
        await entity_index_service(world).index(
            world.workspace_ref_id, domain_ref_id, "SearchDomain", domain_ref_id, []
        )


async def test_an_entity_is_indexed_only_in_its_own_workspace(world: World) -> None:
    """Not under the search domain of another."""
    books = await a_linked_chore(world)
    domain_ref_id = await search_domain_ref_id(world)
    service = entity_index_service(world)

    with pytest.raises(ValueError, match="does not belong to workspace"):
        await service.index(
            EntityId("999"), domain_ref_id, "Chore", books.chore.ref_id, []
        )
    with pytest.raises(ValueError, match="does not belong to workspace"):
        await service.remove(
            workspace_ref_id=EntityId("999"),
            search_domain_ref_id=domain_ref_id,
            entity_type="Chore",
            entity_ref_id=books.chore.ref_id,
        )


async def test_who_sees_an_indexed_entity_is_changed(world: World) -> None:
    """Without indexing it again."""
    books = await a_linked_chore(world)
    await _index(world, books.chore.ref_id, [world.user_ref_id])

    await entity_index_service(world).update_visible_to(
        world.workspace_ref_id,
        await search_domain_ref_id(world),
        "Chore",
        books.chore.ref_id,
        [_BOB],
    )

    assert names_in(await search_for(world, "Books")) == []
    assert names_in(await search_for(world, "Books", user_ref_id=_BOB)) == ["Books"]


async def test_who_sees_an_entity_not_indexed_is_left_alone(world: World) -> None:
    """It is not indexed for it."""
    books = await a_linked_chore(world)

    await entity_index_service(world).update_visible_to(
        world.workspace_ref_id,
        await search_domain_ref_id(world),
        "Chore",
        books.chore.ref_id,
        [_BOB],
    )

    assert names_in(await search_for(world, "Books", user_ref_id=_BOB)) == []
    assert await _record(world, books.chore.ref_id) is None


async def test_an_entity_is_taken_out_of_the_index(world: World) -> None:
    """With the record of where it was."""
    books = await a_linked_chore(world)
    await _index(world, books.chore.ref_id, [world.user_ref_id])

    await entity_index_service(world).remove(
        workspace_ref_id=world.workspace_ref_id,
        search_domain_ref_id=await search_domain_ref_id(world),
        entity_type="Chore",
        entity_ref_id=books.chore.ref_id,
    )

    assert names_in(await search_for(world, "Books")) == []
    assert await _record(world, books.chore.ref_id) is None


async def test_an_entity_not_indexed_is_not_taken_out(world: World) -> None:
    """There is nothing to do."""
    books = await a_linked_chore(world)

    await entity_index_service(world).remove(
        workspace_ref_id=world.workspace_ref_id,
        search_domain_ref_id=await search_domain_ref_id(world),
        entity_type="Chore",
        entity_ref_id=books.chore.ref_id,
    )

    assert await _record(world, books.chore.ref_id) is None
