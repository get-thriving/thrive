"""Builders for locations and the links to them, in a `World`."""

from jupiter.core.apps.chores.testing.builders import chore_create_args
from jupiter.core.apps.chores.use_case.create import ChoreCreateUseCase
from jupiter.core.apps.vacations.sub.vacation.name import VacationName
from jupiter.core.apps.vacations.sub.vacation.use_case.create import (
    VacationCreateArgs,
    VacationCreateUseCase,
)
from jupiter.core.common.sub.locations.root import LocationDomain
from jupiter.core.common.sub.locations.sub.location.gps import GpsCoordinates
from jupiter.core.common.sub.locations.sub.location.name import LocationName
from jupiter.core.common.sub.locations.sub.location.root import Location
from jupiter.core.common.sub.locations.sub.location.use_case.create import (
    LocationCreateArgs,
    LocationCreateUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink

# Two places in London, far enough apart not to be one place.
BIG_BEN = GpsCoordinates(latitude=51.5007, longitude=-0.1246)
TOWER_BRIDGE = GpsCoordinates(latitude=51.5055, longitude=-0.0754)


async def create_location(
    world: World,
    name: str = "Big Ben",
    gps: GpsCoordinates | None = BIG_BEN,
    *,
    as_user: EntityId | None = None,
) -> Location:
    """A location, made the way the WebUI makes one."""
    result = await world.execute(
        LocationCreateUseCase,
        LocationCreateArgs(
            name=LocationName(name), address_line=None, country=None, gps=gps
        ),
        as_user=as_user,
    )
    return result.new_location


async def a_chore(world: World, *, as_user: EntityId | None = None) -> EntityLink:
    """The link to a new chore, which can have one location."""
    result = await world.execute(
        ChoreCreateUseCase, chore_create_args(), as_user=as_user
    )
    return EntityLink.std(NamedEntityTag.CHORE.value, result.new_chore.ref_id)


async def a_vacation(world: World) -> EntityLink:
    """The link to a new vacation, which can have many locations."""
    result = await world.execute(
        VacationCreateUseCase,
        VacationCreateArgs(
            name=VacationName("London"),
            start_date=ADate.from_str("2026-07-01"),
            end_date=ADate.from_str("2026-07-10"),
        ),
    )
    return EntityLink.std(NamedEntityTag.VACATION.value, result.new_vacation.ref_id)


async def location_domain_ref_id(world: World) -> EntityId:
    """The id of the locations of the world's workspace."""
    async with world.uow() as uow:
        domain = await uow.get_for(LocationDomain).load_by_parent(
            world.workspace_ref_id
        )
    return domain.ref_id
