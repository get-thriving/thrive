"""Tests for making a location."""

import pytest
from jupiter.core.common.sub.locations.sub.location.country import CountryCode
from jupiter.core.common.sub.locations.sub.location.name import LocationName
from jupiter.core.common.sub.locations.sub.location.root import Location
from jupiter.core.common.sub.locations.sub.location.use_case.create import (
    LocationCreateArgs,
    LocationCreateUseCase,
)
from jupiter.core.common.sub.locations.testing.builders import (
    BIG_BEN,
    create_location,
    location_domain_ref_id,
)
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError


async def test_makes_a_location_in_the_workspace(world: World) -> None:
    """Under the locations of the user's workspace."""
    location = await create_location(world, "Big Ben", BIG_BEN)

    async with world.uow() as uow:
        stored = await uow.get_for(Location).load_by_id(location.ref_id)
    assert stored.name == LocationName("Big Ben")
    assert stored.gps == BIG_BEN
    assert stored.location_domain.ref_id == await location_domain_ref_id(world)


async def test_reuses_the_same_place(world: World) -> None:
    """Rather than making it twice."""
    first = await create_location(world, "Big Ben", BIG_BEN)

    result = await world.execute(
        LocationCreateUseCase,
        LocationCreateArgs(
            name=LocationName("Big Ben"), address_line=None, country=None, gps=BIG_BEN
        ),
    )

    assert result.deduped
    assert result.new_location.ref_id == first.ref_id


async def test_a_location_with_only_a_country_is_named_after_it(world: World) -> None:
    """It needs something to be called."""
    result = await world.execute(
        LocationCreateUseCase,
        LocationCreateArgs(
            name=None, address_line=None, country=CountryCode.from_raw("GB"), gps=None
        ),
    )

    assert not result.deduped
    assert str(result.new_location.name) != ""


async def test_a_location_needs_something_to_place_it(world: World) -> None:
    """A name, an address, a country or coordinates."""
    with pytest.raises(InputValidationError, match="At least one of"):
        await world.execute(
            LocationCreateUseCase,
            LocationCreateArgs(name=None, address_line=None, country=None, gps=None),
        )
