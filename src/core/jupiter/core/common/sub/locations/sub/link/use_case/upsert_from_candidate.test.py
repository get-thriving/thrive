"""Tests for putting a place found by the resolver on an entity."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.locations.sub.link.use_case.upsert_from_candidate import (
    LocationLinkUpsertFromCandidateArgs,
    LocationLinkUpsertFromCandidateUseCase,
)
from jupiter.core.common.sub.locations.sub.location.gps import GpsCoordinates
from jupiter.core.common.sub.locations.sub.location.name import LocationName
from jupiter.core.common.sub.locations.testing.builders import (
    BIG_BEN,
    TOWER_BRIDGE,
    a_chore,
    a_vacation,
    create_location,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_link import EntityLink


def _candidate(
    owner: EntityLink, name: str, gps: GpsCoordinates
) -> LocationLinkUpsertFromCandidateArgs:
    return LocationLinkUpsertFromCandidateArgs(
        owner=owner,
        name=LocationName(name),
        address_line=None,
        country=None,
        gps=gps,
    )


async def test_makes_the_location_and_puts_it_on_the_entity(world: World) -> None:
    """A new place is a new location."""
    chore = await a_chore(world)

    result = await world.execute(
        LocationLinkUpsertFromCandidateUseCase, _candidate(chore, "Big Ben", BIG_BEN)
    )

    assert not result.deduped
    assert result.new_location.name == LocationName("Big Ben")
    assert result.location_link.locations_ref_ids == [result.new_location.ref_id]


async def test_reuses_a_location_that_is_already_there(world: World) -> None:
    """The same place, near enough and named alike, is not made twice."""
    existing = await create_location(world, "Big Ben", BIG_BEN)
    chore = await a_chore(world)

    result = await world.execute(
        LocationLinkUpsertFromCandidateUseCase, _candidate(chore, "Big Ben", BIG_BEN)
    )

    assert result.deduped
    assert result.new_location.ref_id == existing.ref_id


async def test_a_chore_has_its_location_replaced(world: World) -> None:
    """It has one place."""
    chore = await a_chore(world)
    await world.execute(
        LocationLinkUpsertFromCandidateUseCase, _candidate(chore, "Big Ben", BIG_BEN)
    )

    result = await world.execute(
        LocationLinkUpsertFromCandidateUseCase,
        _candidate(chore, "Tower Bridge", TOWER_BRIDGE),
    )

    assert result.location_link.locations_ref_ids == [result.new_location.ref_id]


async def test_a_vacation_has_the_location_added(world: World) -> None:
    """Once, however many times it is added."""
    vacation = await a_vacation(world)
    first = await world.execute(
        LocationLinkUpsertFromCandidateUseCase, _candidate(vacation, "Big Ben", BIG_BEN)
    )
    second = await world.execute(
        LocationLinkUpsertFromCandidateUseCase,
        _candidate(vacation, "Tower Bridge", TOWER_BRIDGE),
    )
    again = await world.execute(
        LocationLinkUpsertFromCandidateUseCase, _candidate(vacation, "Big Ben", BIG_BEN)
    )

    assert again.location_link.locations_ref_ids == [
        first.new_location.ref_id,
        second.new_location.ref_id,
    ]


async def test_another_user_cannot_locate_the_users_entities(world: World) -> None:
    """Locations are a namespace of one workspace."""
    chore = await a_chore(world)
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            LocationLinkUpsertFromCandidateUseCase,
            _candidate(chore, "Big Ben", BIG_BEN),
            as_user=other_user,
        )
