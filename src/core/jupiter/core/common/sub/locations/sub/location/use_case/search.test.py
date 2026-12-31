"""Tests for searching the locations of a workspace."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.locations.sub.location.use_case.search import (
    LocationSearchArgs,
    LocationSearchUseCase,
)
from jupiter.core.common.sub.locations.testing.builders import (
    TOWER_BRIDGE,
    create_location,
)
from jupiter.core.common.sub.search.limit import SearchLimit
from jupiter.core.common.sub.search.query import SearchQuery
from jupiter.core.testing.world import World


async def test_finds_the_locations_that_match(world: World) -> None:
    """Of the user's workspace, and asks the resolver for candidates."""
    await create_location(world, "Big Ben")
    await create_location(world, "Tower Bridge", TOWER_BRIDGE)
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    await create_location(world, "Big Ben, Bob's", as_user=other_user)

    result = await world.execute(
        LocationSearchUseCase,
        LocationSearchArgs(
            query=SearchQuery("big"),
            limit=None,
            include_archived=None,
            include_candidates=None,
        ),
    )

    assert [str(location.name) for location in result.locations] == ["Big Ben"]
    # The world's resolver finds nothing.
    assert result.candidates == []


async def test_limits_what_it_finds(world: World) -> None:
    """To as many as asked."""
    await create_location(world, "Big Ben")
    await create_location(world, "Tower Bridge", TOWER_BRIDGE)

    result = await world.execute(
        LocationSearchUseCase,
        LocationSearchArgs(
            query=SearchQuery("b"),
            limit=SearchLimit(1),
            include_archived=None,
            include_candidates=False,
        ),
    )

    assert len(result.locations) == 1
