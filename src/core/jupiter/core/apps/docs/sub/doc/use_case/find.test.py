"""Tests for finding docs."""

from jupiter.core.apps.docs.sub.doc.use_case.archive import (
    DocArchiveArgs,
    DocArchiveUseCase,
)
from jupiter.core.apps.docs.sub.doc.use_case.find import (
    DocFindArgs,
    DocFindResult,
    DocFindUseCase,
)
from jupiter.core.apps.docs.testing.builders import a_tree, dir_link, doc_link
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _find(
    world: World,
    *,
    include_notes: bool = False,
    include_tags: bool = False,
    allow_archived: bool = False,
    filter_ref_ids: list[EntityId] | None = None,
    as_user: EntityId | None = None,
) -> DocFindResult:
    return await world.execute(
        DocFindUseCase,
        DocFindArgs(
            include_notes=include_notes,
            allow_archived=allow_archived,
            include_tags=include_tags,
            filter_ref_ids=filter_ref_ids,
        ),
        as_user=as_user,
    )


def _names(result: DocFindResult) -> set[str]:
    return {str(entry.doc.name) for entry in result.entries}


async def test_docs_are_found_with_what_was_asked_for(world: World) -> None:
    """Notes and tags only when asked, the location always."""
    _, _, pancakes, sponge = await a_tree(world)
    await dress_up(world, doc_link(pancakes), contact=False, note=False)

    bare = await _find(world)
    full = await _find(world, include_notes=True, include_tags=True)

    assert _names(bare) == {"Pancakes", "Sponge"}
    by_name = {str(entry.doc.name): entry for entry in full.entries}
    assert [str(tag.name) for tag in by_name["Pancakes"].tags] == ["home"]
    assert by_name["Pancakes"].location is not None
    assert by_name["Pancakes"].note is not None
    assert by_name["Sponge"].location is None
    assert by_name["Pancakes"].owner.ref_id == world.user_ref_id
    assert by_name["Pancakes"].access_status.access_level == AccessLevel.OWNER
    assert all(entry.note is None and entry.tags == [] for entry in bare.entries)


async def test_docs_are_filtered_and_archived_ones_found_when_asked(
    world: World,
) -> None:
    """By their ids."""
    _, _, pancakes, sponge = await a_tree(world)
    await world.execute(DocArchiveUseCase, DocArchiveArgs(ref_id=pancakes.ref_id))

    assert _names(await _find(world)) == {"Sponge"}
    assert _names(await _find(world, allow_archived=True)) == {"Pancakes", "Sponge"}
    assert _names(
        await _find(world, allow_archived=True, filter_ref_ids=[sponge.ref_id])
    ) == {"Sponge"}
    assert (await _find(world, filter_ref_ids=[EntityId("999")])).entries == []


async def test_the_docs_shared_with_one_are_found_by_them(world: World) -> None:
    """Those in a shared directory too, not the rest of the owner's."""
    bob = await another_user(world)
    _, cakes, _, _ = await a_tree(world)
    await invite(world, dir_link(cakes), bob)

    result = await _find(world, as_user=bob)

    assert _names(result) == {"Sponge"}
    assert result.entries[0].owner.ref_id == world.user_ref_id
    assert result.entries[0].access_status.access_level == AccessLevel.READER
