"""Tests for finding travel wishes."""

from typing import Any

from jupiter.core.apps.vacations.sub.travel_wish.use_case.archive import (
    TravelWishArchiveArgs,
    TravelWishArchiveUseCase,
)
from jupiter.core.apps.vacations.sub.travel_wish.use_case.find import (
    TravelWishFindArgs,
    TravelWishFindResult,
    TravelWishFindUseCase,
)
from jupiter.core.apps.vacations.testing.builders import (
    a_travel_wish,
    travel_wish_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _find(
    world: World, *, as_user: EntityId | None = None, **overrides: Any
) -> TravelWishFindResult:
    fields: dict[str, Any] = {
        "allow_archived": None,
        "include_tags": None,
        "filter_ref_ids": None,
    }
    fields.update(overrides)
    return await world.execute(
        TravelWishFindUseCase, TravelWishFindArgs(**fields), as_user=as_user
    )


def _names(result: TravelWishFindResult) -> list[str]:
    return sorted(str(entry.travel_wish.name) for entry in result.entries)


async def test_nothing_is_found_when_there_are_no_wishes(world: World) -> None:
    """An empty list."""
    assert (await _find(world)).entries == []


async def test_wishes_are_found_with_their_contacts_and_places(world: World) -> None:
    """Those always come; tags only when asked for."""
    wish = await a_travel_wish(world, "Kyoto")
    await a_travel_wish(world, "Lima")
    await dress_up(world, travel_wish_link(wish), note=False)

    plain = await _find(world)
    tagged = await _find(world, include_tags=True)

    by_name = {str(entry.travel_wish.name): entry for entry in plain.entries}
    kyoto = by_name["Kyoto"]
    assert [str(contact.name) for contact in kyoto.contacts] == ["Grace"]
    assert [str(location.name) for location in kyoto.locations] == ["Big Ben"]
    assert kyoto.tags == []
    assert kyoto.owner.ref_id == world.user_ref_id
    assert kyoto.access_status.access_level == AccessLevel.OWNER
    assert [str(location.name) for location in by_name["Lima"].locations] == ["Lima"]
    assert by_name["Lima"].contacts == []
    tagged_by_name = {str(entry.travel_wish.name): entry for entry in tagged.entries}
    assert [str(tag.name) for tag in tagged_by_name["Kyoto"].tags] == ["home"]
    assert tagged_by_name["Lima"].tags == []


async def test_archived_wishes_are_found_only_when_asked_for(world: World) -> None:
    """Otherwise they are left out."""
    gone = await a_travel_wish(world, "Kyoto")
    await a_travel_wish(world, "Lima")
    await world.execute(
        TravelWishArchiveUseCase, TravelWishArchiveArgs(ref_id=gone.ref_id)
    )

    assert _names(await _find(world)) == ["Lima"]
    assert _names(await _find(world, allow_archived=True)) == ["Kyoto", "Lima"]


async def test_wishes_are_found_by_id(world: World) -> None:
    """Only those named."""
    first = await a_travel_wish(world, "Kyoto")
    await a_travel_wish(world, "Lima")

    assert _names(await _find(world, filter_ref_ids=[first.ref_id])) == ["Kyoto"]


async def test_another_users_wishes_are_found_once_shared(world: World) -> None:
    """Not before."""
    bob = await another_user(world)
    wish = await a_travel_wish(world)

    assert (await _find(world, as_user=bob)).entries == []

    await invite(world, travel_wish_link(wish), bob)

    (entry,) = (await _find(world, as_user=bob)).entries
    assert entry.travel_wish.ref_id == wish.ref_id
    assert entry.access_status.access_level == AccessLevel.READER
