"""Tests for finding smart lists."""

from typing import Any

from jupiter.core.apps.smart_lists.sub.item.use_case.update import (
    SmartListItemUpdateArgs,
    SmartListItemUpdateUseCase,
)
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
    smart_list_item_link,
    smart_list_link,
)
from jupiter.core.apps.smart_lists.use_case.archive import (
    SmartListArchiveArgs,
    SmartListArchiveUseCase,
)
from jupiter.core.apps.smart_lists.use_case.find import (
    SmartListFindArgs,
    SmartListFindResult,
    SmartListFindUseCase,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


async def _find(
    world: World, *, as_user: EntityId | None = None, **overrides: Any
) -> SmartListFindResult:
    fields: dict[str, Any] = {
        "allow_archived": None,
        "include_notes": None,
        "include_tags": None,
        "include_items": None,
        "include_item_notes": None,
        "filter_ref_ids": None,
        "filter_is_done": None,
        "filter_tag_names": None,
        "filter_tag_ref_id": None,
        "filter_item_ref_id": None,
    }
    fields.update(overrides)
    return await world.execute(
        SmartListFindUseCase, SmartListFindArgs(**fields), as_user=as_user
    )


def _names(result: SmartListFindResult) -> list[str]:
    return sorted(str(entry.smart_list.name) for entry in result.entries)


async def test_nothing_is_found_when_there_are_no_smart_lists(world: World) -> None:
    """An empty list."""
    assert (await _find(world)).entries == []


async def test_only_the_smart_lists_are_found_by_default(world: World) -> None:
    """With their owner and access, but nothing else."""
    smart_list = await a_smart_list(world)
    await a_smart_list_item(world, smart_list.ref_id)
    await dress_up(world, smart_list_link(smart_list), contact=False, location=False)

    (entry,) = (await _find(world)).entries

    assert entry.smart_list == smart_list
    assert entry.tags == []
    assert entry.note is None
    assert entry.smart_list_items is None
    assert entry.smart_list_item_notes is None
    assert entry.smart_list_item_generic_tags == {}
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.access_level == AccessLevel.OWNER


async def test_each_list_comes_with_only_its_own_items(world: World) -> None:
    """Their tags and notes too, not those of the other lists' items."""
    books = await a_smart_list(world, "Books")
    films = await a_smart_list(world, "Films")
    dune = await a_smart_list_item(world, books.ref_id, "Dune")
    alien = await a_smart_list_item(world, films.ref_id, "Alien")
    await dress_up(world, smart_list_link(books), contact=False, location=False)
    await dress_up(world, smart_list_item_link(dune))
    await dress_up(world, smart_list_item_link(alien))

    result = await _find(
        world,
        include_notes=True,
        include_tags=True,
        include_items=True,
        include_item_notes=True,
    )

    by_name = {str(entry.smart_list.name): entry for entry in result.entries}
    for name, own in (("Books", dune), ("Films", alien)):
        entry = by_name[name]
        assert entry.smart_list_items is not None
        assert [it.ref_id for it in entry.smart_list_items] == [own.ref_id]
        assert entry.smart_list_item_generic_tags is not None
        assert list(entry.smart_list_item_generic_tags) == [own.ref_id]
        assert entry.smart_list_item_notes is not None
        assert [note.owner.ref_id for note in entry.smart_list_item_notes] == [
            own.ref_id
        ]
    assert [str(tag.name) for tag in by_name["Books"].tags] == ["home"]
    assert by_name["Books"].note is not None
    assert by_name["Films"].tags == []
    assert by_name["Films"].note is None


async def test_items_are_found_by_id_and_doneness(world: World) -> None:
    """Each filter narrows the items that come."""
    books = await a_smart_list(world)
    dune = await a_smart_list_item(world, books.ref_id, "Dune")
    emma = await a_smart_list_item(world, books.ref_id, "Emma")
    await world.execute(
        SmartListItemUpdateUseCase,
        SmartListItemUpdateArgs(
            ref_id=emma.ref_id,
            name=UpdateAction.do_nothing(),
            is_done=UpdateAction.change_to(True),
            url=UpdateAction.do_nothing(),
        ),
    )

    def items(result: SmartListFindResult) -> list[EntityId]:
        (entry,) = result.entries
        assert entry.smart_list_items is not None
        return [it.ref_id for it in entry.smart_list_items]

    done = await _find(world, include_items=True, filter_is_done=True)
    not_done = await _find(world, include_items=True, filter_is_done=False)
    by_id = await _find(world, include_items=True, filter_item_ref_id=[dune.ref_id])

    assert items(done) == [emma.ref_id]
    assert items(not_done) == [dune.ref_id]
    assert items(by_id) == [dune.ref_id]


async def test_archived_smart_lists_are_found_only_when_asked_for(
    world: World,
) -> None:
    """Otherwise they are left out."""
    gone = await a_smart_list(world, "Gone")
    await a_smart_list(world, "Kept")
    await world.execute(
        SmartListArchiveUseCase, SmartListArchiveArgs(ref_id=gone.ref_id)
    )

    assert _names(await _find(world)) == ["Kept"]
    assert _names(await _find(world, allow_archived=True)) == ["Gone", "Kept"]
    assert _names(await _find(world, filter_ref_ids=[gone.ref_id])) == []


async def test_another_users_smart_lists_are_found_once_shared(world: World) -> None:
    """With their items, which the sharing reaches too."""
    bob = await another_user(world)
    smart_list = await a_smart_list(world)
    await a_smart_list_item(world, smart_list.ref_id)

    assert (await _find(world, as_user=bob)).entries == []

    await invite(world, smart_list_link(smart_list), bob)

    (entry,) = (await _find(world, as_user=bob, include_items=True)).entries
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.access_level == AccessLevel.READER
    assert entry.smart_list_items is not None
    assert len(entry.smart_list_items) == 1


async def test_item_notes_without_the_items_are_none(world: World) -> None:
    """There are no items to have them."""
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    await dress_up(world, smart_list_item_link(item), contact=False, location=False)

    (entry,) = (await _find(world, include_item_notes=True)).entries

    assert entry.smart_list_items is None
    assert entry.smart_list_item_notes == []
