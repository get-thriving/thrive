"""Tests for the Sqlite repositories of locations."""

from jupiter.core.common.sub.locations.impl.sqlite_repository import (
    SqliteLocationLinkRepository,
    SqliteLocationRepository,
)
from jupiter.core.common.sub.locations.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands these out."""
    await repository_checks.repositories_are(
        sqlite_world, SqliteLocationRepository, SqliteLocationLinkRepository
    )


async def test_search_matches_the_name_address_and_country(sqlite_world: World) -> None:
    """In any case, the key locations first, then by name."""
    await repository_checks.search_matches_the_name_address_and_country(sqlite_world)


async def test_search_takes_wildcards_literally(sqlite_world: World) -> None:
    """A `%` or a `_` in the query is that character, not a pattern."""
    await repository_checks.search_takes_wildcards_literally(sqlite_world)


async def test_search_leaves_archived_locations_out(sqlite_world: World) -> None:
    """Unless asked for them."""
    await repository_checks.search_leaves_archived_locations_out(sqlite_world)


async def test_search_limits_what_it_finds(sqlite_world: World) -> None:
    """To as many as asked."""
    await repository_checks.search_limits_what_it_finds(sqlite_world)


async def test_a_gps_box_holds_the_locations_inside_it(sqlite_world: World) -> None:
    """And none outside it, nor any with no coordinates."""
    await repository_checks.a_gps_box_holds_the_locations_inside_it(sqlite_world)


async def test_a_location_link_is_keyed_by_its_owner(sqlite_world: World) -> None:
    """Upserting the link of an owner again changes its locations."""
    await repository_checks.a_location_link_is_keyed_by_its_owner(sqlite_world)


async def test_links_are_found_by_a_location_they_hold(sqlite_world: World) -> None:
    """Whichever place in the list it is in."""
    await repository_checks.links_are_found_by_a_location_they_hold(sqlite_world)
