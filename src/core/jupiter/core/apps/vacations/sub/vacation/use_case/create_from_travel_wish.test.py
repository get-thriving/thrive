"""Tests for making a vacation out of a travel wish."""

import pytest
from jupiter.core.apps.vacations.sub.travel_wish.root import TravelWish
from jupiter.core.apps.vacations.sub.vacation.use_case.create_from_travel_wish import (
    VacationCreateFromTravelWishArgs,
    VacationCreateFromTravelWishResult,
    VacationCreateFromTravelWishUseCase,
)
from jupiter.core.apps.vacations.testing.builders import (
    a_travel_wish,
    travel_wish_link,
    vacation_link,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    status_of,
)
from jupiter.core.common.sub.contacts.sub.link.root import ContactLink
from jupiter.core.common.sub.locations.sub.link.root import LocationLink
from jupiter.core.common.sub.locations.sub.link.use_case.upsert import (
    LocationLinkUpsertArgs,
    LocationLinkUpsertUseCase,
)
from jupiter.core.common.sub.tags.sub.link.root import TagLink
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId


async def _go(
    world: World, wish: TravelWish, *, as_user: EntityId | None = None
) -> VacationCreateFromTravelWishResult:
    return await world.execute(
        VacationCreateFromTravelWishUseCase,
        VacationCreateFromTravelWishArgs(
            travel_wish_ref_id=wish.ref_id,
            start_date=ADate.from_str("2026-09-01"),
            end_date=ADate.from_str("2026-09-05"),
        ),
        as_user=as_user,
    )


async def test_a_bare_wish_makes_a_vacation_to_its_place(world: World) -> None:
    """Named after it, with its days and its place, and the wish is fulfilled."""
    wish = await a_travel_wish(world, "Kyoto")

    result = await _go(world, wish)

    vacation = result.new_vacation
    link = vacation_link(vacation)
    assert str(vacation.name) == "Kyoto"
    assert vacation.vacation_collection == wish.vacation_collection
    assert result.new_time_event_block.owner == link
    assert result.new_time_event_block.duration_days == 5
    async with world.uow() as uow:
        stored_wish = await uow.get_for(TravelWish).load_by_id(
            wish.ref_id, allow_archived=True
        )
        locations = await uow.get_for(LocationLink).find_all_generic(owner=link)
        tags = await uow.get_for(TagLink).find_all_generic(owner=link)
        contacts = await uow.get_for(ContactLink).find_all_generic(owner=link)
    assert stored_wish.archived
    assert stored_wish.archival_reason == JupiterArchivalReason.USER.value
    assert len(locations) == 1
    assert (tags, contacts) == ([], [])


async def test_the_vacation_takes_what_hung_off_the_wish(world: World) -> None:
    """Its tags, contacts and places."""
    wish = await a_travel_wish(world, "Kyoto")
    await dress_up(world, travel_wish_link(wish), note=False)
    async with world.uow() as uow:
        wish_location = await uow.get_for(LocationLink).find_all_generic(
            owner=travel_wish_link(wish)
        )

    result = await _go(world, wish)

    link = vacation_link(result.new_vacation)
    async with world.uow() as uow:
        (tag_link,) = await uow.get_for(TagLink).find_all_generic(owner=link)
        (contact_link,) = await uow.get_for(ContactLink).find_all_generic(owner=link)
        (location_link,) = await uow.get_for(LocationLink).find_all_generic(owner=link)
    assert len(tag_link.ref_ids) == 1
    assert len(contact_link.contacts_ref_ids) == 1
    assert location_link.locations_ref_ids == wish_location[0].locations_ref_ids


async def test_a_wish_whose_places_were_cleared_makes_a_vacation_to_nowhere(
    world: World,
) -> None:
    """Nothing to take."""
    wish = await a_travel_wish(world, "Kyoto")
    await world.execute(
        LocationLinkUpsertUseCase,
        LocationLinkUpsertArgs(owner=travel_wish_link(wish), locations_ref_ids=[]),
    )

    result = await _go(world, wish)

    async with world.uow() as uow:
        locations = await uow.get_for(LocationLink).find_all_generic(
            owner=vacation_link(result.new_vacation)
        )
    assert locations == []


async def test_the_maker_owns_the_vacation(world: World) -> None:
    """Whoever turns the wish into a vacation."""
    wish = await a_travel_wish(world)

    result = await _go(world, wish)

    status = await status_of(
        world, vacation_link(result.new_vacation), world.user_ref_id
    )
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_a_reader_of_the_wish_cannot_make_a_vacation_of_it(
    world: World,
) -> None:
    """It would archive the wish, which is changing it."""
    bob = await another_user(world)
    wish = await a_travel_wish(world)
    await invite(world, travel_wish_link(wish), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _go(world, wish, as_user=bob)


async def test_a_writer_of_the_wish_makes_a_vacation_its_owner_owns(
    world: World,
) -> None:
    """It is filed where the wish was, so it is the owner's; the writer still writes."""
    bob = await another_user(world)
    wish = await a_travel_wish(world)
    await invite(world, travel_wish_link(wish), bob, level=AccessLevel.WRITER)

    result = await _go(world, wish, as_user=bob)

    link = vacation_link(result.new_vacation)
    owner = await status_of(world, link, world.user_ref_id)
    writer = await status_of(world, link, bob)
    assert result.new_vacation.vacation_collection == wish.vacation_collection
    assert owner is not None
    assert owner.access_level == AccessLevel.OWNER
    assert writer is not None
    assert writer.access_level == AccessLevel.WRITER
