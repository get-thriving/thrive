"""Builders for vacations and travel wishes, in a `World`."""

from jupiter.core.apps.vacations.sub.travel_wish.root import TravelWish
from jupiter.core.apps.vacations.sub.travel_wish.use_case.create import (
    TravelWishCreateArgs,
    TravelWishCreateUseCase,
)
from jupiter.core.apps.vacations.sub.vacation.name import VacationName
from jupiter.core.apps.vacations.sub.vacation.root import Vacation
from jupiter.core.apps.vacations.sub.vacation.use_case.create import (
    VacationCreateArgs,
    VacationCreateResult,
    VacationCreateUseCase,
)
from jupiter.core.common.sub.locations.testing.builders import create_location
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


async def a_vacation(
    world: World,
    name: str = "Beach",
    start_date: str = "2026-07-01",
    end_date: str = "2026-07-10",
    *,
    as_user: EntityId | None = None,
) -> VacationCreateResult:
    """A vacation and its block of days, made the way the WebUI makes them."""
    return await world.execute(
        VacationCreateUseCase,
        VacationCreateArgs(
            name=VacationName(name),
            start_date=ADate.from_str(start_date),
            end_date=ADate.from_str(end_date),
        ),
        as_user=as_user,
    )


async def a_travel_wish(
    world: World, place: str = "Kyoto", *, as_user: EntityId | None = None
) -> TravelWish:
    """A wish to travel to a new place of the user's, named after it."""
    location = await create_location(world, place, as_user=as_user)
    result = await world.execute(
        TravelWishCreateUseCase,
        TravelWishCreateArgs(location_ref_id=location.ref_id),
        as_user=as_user,
    )
    return result.new_travel_wish


def vacation_link(vacation: Vacation) -> EntityLink:
    """The link to a vacation, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.VACATION.value, vacation.ref_id)


def travel_wish_link(travel_wish: TravelWish) -> EntityLink:
    """The link to a travel wish, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.TRAVEL_WISH.value, travel_wish.ref_id)
