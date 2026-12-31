"""Tests for loading the locations of a link."""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.locations.sub.link.root import LocationLink
from jupiter.core.common.sub.locations.sub.link.service.load import (
    LoadLocationForLinkService,
    LoadLocationsForLinkService,
)
from jupiter.core.common.sub.locations.sub.location.root import Location
from jupiter.core.common.sub.locations.testing.builders import (
    TOWER_BRIDGE,
    create_location,
    location_domain_ref_id,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink

_VACATION = EntityLink.std(NamedEntityTag.VACATION.value, EntityId("6"))


async def _link(world: World, *ref_ids: EntityId) -> LocationLink:
    return LocationLink.new_location_link(
        world.domain_context(),
        await location_domain_ref_id(world),
        _VACATION,
        list(ref_ids),
    )


async def test_loads_the_locations_in_the_links_order(world: World) -> None:
    """Not the order they were made in."""
    big_ben = await create_location(world, "Big Ben")
    bridge = await create_location(world, "Tower Bridge", TOWER_BRIDGE)
    link = await _link(world, bridge.ref_id, big_ben.ref_id)

    async with world.uow() as uow:
        locations = await LoadLocationsForLinkService().do_it(uow, link)
        first = await LoadLocationForLinkService().do_it(uow, link)

    assert [str(location.name) for location in locations] == ["Tower Bridge", "Big Ben"]
    assert first is not None
    assert first.ref_id == bridge.ref_id


async def test_leaves_archived_locations_out_unless_asked(world: World) -> None:
    """And the ones that are gone."""
    big_ben = await create_location(world, "Big Ben")
    async with world.uow() as uow:
        await uow.get_for(Location).save(
            big_ben.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )
    link = await _link(world, big_ben.ref_id, EntityId("999"))

    async with world.uow() as uow:
        hidden = await LoadLocationsForLinkService().do_it(uow, link)
        shown = await LoadLocationsForLinkService().do_it(
            uow, link, allow_archived=True
        )
        first = await LoadLocationForLinkService().do_it(uow, link)

    assert hidden == []
    assert [location.ref_id for location in shown] == [big_ben.ref_id]
    assert first is None


async def test_no_link_has_no_locations(world: World) -> None:
    """Nor does an empty one."""
    async with world.uow() as uow:
        assert await LoadLocationsForLinkService().do_it(uow, None) == []
        assert await LoadLocationsForLinkService().do_it(uow, await _link(world)) == []
        assert await LoadLocationForLinkService().do_it(uow, None) is None
