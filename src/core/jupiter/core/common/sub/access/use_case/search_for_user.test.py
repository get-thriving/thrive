"""Tests for finding users to share with, by name or email."""

from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.common.sub.access.use_case.search_for_user import (
    SearchForUserArgs,
    SearchForUserUseCase,
)
from jupiter.core.common.sub.search.limit import SearchLimit
from jupiter.core.common.sub.search.query import SearchQuery
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _search(world: World, query: str) -> list[EntityId]:
    result = await world.execute(
        SearchForUserUseCase,
        SearchForUserArgs(query=SearchQuery(query), limit=SearchLimit(10)),
    )
    return [user.ref_id for user in result.users]


async def test_users_are_found_by_how_their_name_or_email_starts(
    world: World,
) -> None:
    """Whatever the case, but not the one searching."""
    bob = await another_user(world, "Bob", "bob@example.com")
    cat = await another_user(world, "Cat", "cathy@example.org")
    dan = await another_user(world, "Daniel", "dan@example.com")

    assert await _search(world, "BO") == [bob]
    assert await _search(world, "cathy") == [cat]
    assert await _search(world, "Dan") == [dan]
    assert await _search(world, "example") == []
    assert await _search(world, "Ada") == []


async def test_a_query_too_short_finds_no_one(world: World) -> None:
    """Spaces do not count."""
    await another_user(world, "Bob", "bob@example.com")

    assert await _search(world, " b ") == []
