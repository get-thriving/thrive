"""What every repository of locations does, on each backend. See ADR 0027.

The repositories of SQLite and of Postgres are the same but for their SQL, so
their tests share these checks, each on a `World` of its own backend.
"""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.locations.sub.link.root import (
    LocationLink,
    LocationLinkRepository,
)
from jupiter.core.common.sub.locations.sub.location.address_line import AddressLine
from jupiter.core.common.sub.locations.sub.location.country import CountryCode
from jupiter.core.common.sub.locations.sub.location.gps import GpsCoordinates
from jupiter.core.common.sub.locations.sub.location.name import LocationName
from jupiter.core.common.sub.locations.sub.location.root import (
    Location,
    LocationRepository,
)
from jupiter.core.common.sub.locations.testing.builders import (
    BIG_BEN,
    TOWER_BRIDGE,
    location_domain_ref_id,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


async def repositories_are(
    world: World, location_repository: type, location_link_repository: type
) -> None:
    """The storage hands out the repositories of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(LocationRepository), location_repository)
        assert isinstance(uow.get(LocationLinkRepository), location_link_repository)


async def _store(
    world: World,
    name: str,
    *,
    gps: GpsCoordinates | None = None,
    address_line: str | None = None,
    country: str | None = None,
    is_key: bool = False,
    archived: bool = False,
) -> Location:
    domain_ref_id = await location_domain_ref_id(world)
    ctx = world.domain_context()
    async with world.uow() as uow:
        location = await uow.get_for(Location).create(
            Location.new_location(
                ctx,
                domain_ref_id,
                LocationName(name),
                is_key,
                AddressLine(address_line) if address_line else None,
                CountryCode(country) if country else None,
                gps,
            )
        )
        if archived:
            location = await uow.get_for(Location).save(
                location.mark_archived(ctx, JupiterArchivalReason.USER)
            )
    return location


async def _search(
    world: World, query: str, *, allow_archived: bool = False
) -> list[str]:
    async with world.uow() as uow:
        found = await uow.get(LocationRepository).search(
            await location_domain_ref_id(world),
            query,
            10,
            allow_archived=allow_archived,
        )
    return [str(location.name) for location in found]


async def search_matches_the_name_address_and_country(world: World) -> None:
    """In any case, the key locations first, then by name."""
    await _store(world, "Big Ben", address_line="Westminster, London", country="GB")
    await _store(
        world, "Tower Bridge", address_line="Tower Bridge Rd, London", is_key=True
    )
    await _store(world, "Eiffel Tower", country="FR")

    assert await _search(world, "london") == ["Tower Bridge", "Big Ben"]
    assert await _search(world, "TOWER") == ["Tower Bridge", "Eiffel Tower"]
    assert await _search(world, " fr ") == ["Eiffel Tower"]
    assert await _search(world, "Rome") == []


async def search_takes_wildcards_literally(world: World) -> None:
    """A `%` or a `_` in the query is that character, not a pattern."""
    await _store(world, "100% Coffee")
    await _store(world, "Coffee Shop")

    assert await _search(world, "%") == ["100% Coffee"]
    assert await _search(world, "_") == []


async def search_leaves_archived_locations_out(world: World) -> None:
    """Unless asked for them."""
    await _store(world, "Old Office", archived=True)

    assert await _search(world, "office") == []
    assert await _search(world, "office", allow_archived=True) == ["Old Office"]


async def search_limits_what_it_finds(world: World) -> None:
    """To as many as asked."""
    for index in range(5):
        await _store(world, f"Cafe {index}")

    async with world.uow() as uow:
        found = await uow.get(LocationRepository).search(
            await location_domain_ref_id(world), "cafe", 2
        )
    assert [str(location.name) for location in found] == ["Cafe 0", "Cafe 1"]


async def a_gps_box_holds_the_locations_inside_it(world: World) -> None:
    """And none outside it, nor any with no coordinates, nor archived unless asked."""
    await _store(world, "Big Ben", gps=BIG_BEN)
    await _store(world, "Old Big Ben", gps=BIG_BEN, archived=True)
    await _store(world, "Tower Bridge", gps=TOWER_BRIDGE)
    await _store(world, "Nowhere")

    async with world.uow() as uow:
        repository = uow.get(LocationRepository)
        domain_ref_id = await location_domain_ref_id(world)
        found = await repository.find_in_gps_box(
            domain_ref_id, 51.50, 51.51, -0.13, -0.12
        )
        with_archived = await repository.find_in_gps_box(
            domain_ref_id, 51.50, 51.51, -0.13, -0.12, allow_archived=True
        )
    assert [str(location.name) for location in found] == ["Big Ben"]
    assert sorted(str(location.name) for location in with_archived) == [
        "Big Ben",
        "Old Big Ben",
    ]


async def a_location_link_is_keyed_by_its_owner(world: World) -> None:
    """Upserting the link of an owner again changes its locations."""
    domain_ref_id = await location_domain_ref_id(world)
    ctx = world.domain_context()
    owner = EntityLink.std(NamedEntityTag.VACATION.value, EntityId("1"))

    async with world.uow() as uow:
        repository = uow.get(LocationLinkRepository)
        assert await repository.load_optional_for_owner(owner) is None
        first = await repository.upsert(
            LocationLink.new_location_link(ctx, domain_ref_id, owner, [EntityId("10")])
        )
        second = await repository.upsert(
            LocationLink.new_location_link(
                ctx, domain_ref_id, owner, [EntityId("11"), EntityId("12")]
            )
        )
        loaded = await repository.load_optional_for_owner(owner)

    assert first.ref_id == second.ref_id
    assert (first.version, second.version) == (1, 2)
    assert loaded is not None
    assert loaded.ref_id == first.ref_id
    assert loaded.version == 2
    assert loaded.locations_ref_ids == [EntityId("11"), EntityId("12")]


async def links_are_found_by_a_location_they_hold(world: World) -> None:
    """Whichever place in the list it is in."""
    domain_ref_id = await location_domain_ref_id(world)
    ctx = world.domain_context()
    vacation = EntityLink.std(NamedEntityTag.VACATION.value, EntityId("1"))
    wish = EntityLink.std(NamedEntityTag.TRAVEL_WISH.value, EntityId("2"))
    chore = EntityLink.std(NamedEntityTag.CHORE.value, EntityId("3"))

    async with world.uow() as uow:
        repository = uow.get(LocationLinkRepository)
        for owner, ref_ids in (
            (vacation, ["10", "11"]),
            (wish, ["11"]),
            (chore, ["12"]),
        ):
            await repository.upsert(
                LocationLink.new_location_link(
                    ctx, domain_ref_id, owner, [EntityId(ref_id) for ref_id in ref_ids]
                )
            )
        holding_11 = await repository.find_all_containing_location(
            domain_ref_id, EntityId("11")
        )
        holding_1 = await repository.find_all_containing_location(
            domain_ref_id, EntityId("1")
        )
        wish_link = await repository.load_optional_for_owner(wish)
        assert wish_link is not None
        await repository.save(wish_link.mark_archived(ctx, JupiterArchivalReason.USER))
        live_holding_11 = await repository.find_all_containing_location(
            domain_ref_id, EntityId("11")
        )
        every_holding_11 = await repository.find_all_containing_location(
            domain_ref_id, EntityId("11"), allow_archived=True
        )

    assert sorted(link.owner.the_type for link in holding_11) == [
        "TravelWish",
        "Vacation",
    ]
    assert holding_1 == []
    assert [link.owner.the_type for link in live_holding_11] == ["Vacation"]
    assert len(every_holding_11) == 2
