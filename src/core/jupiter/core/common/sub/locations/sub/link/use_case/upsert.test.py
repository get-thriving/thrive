"""Tests for putting locations on an entity."""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.locations.sub.link.use_case.upsert import (
    LocationLinkUpsertArgs,
    LocationLinkUpsertUseCase,
)
from jupiter.core.common.sub.locations.sub.location.root import Location
from jupiter.core.common.sub.locations.testing.builders import (
    TOWER_BRIDGE,
    a_chore,
    a_vacation,
    create_location,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_puts_the_locations_on_the_entity(world: World) -> None:
    """Once each, and again replaces them."""
    vacation = await a_vacation(world)
    big_ben = await create_location(world, "Big Ben")
    bridge = await create_location(world, "Tower Bridge", TOWER_BRIDGE)

    first = await world.execute(
        LocationLinkUpsertUseCase,
        LocationLinkUpsertArgs(
            owner=vacation,
            locations_ref_ids=[bridge.ref_id, big_ben.ref_id, bridge.ref_id],
        ),
    )
    second = await world.execute(
        LocationLinkUpsertUseCase,
        LocationLinkUpsertArgs(owner=vacation, locations_ref_ids=[big_ben.ref_id]),
    )

    assert first.location_link.locations_ref_ids == [bridge.ref_id, big_ben.ref_id]
    assert second.location_link.ref_id == first.location_link.ref_id
    assert second.location_link.locations_ref_ids == [big_ben.ref_id]


async def test_no_locations_clears_them(world: World) -> None:
    """An empty list is no locations."""
    chore = await a_chore(world)
    location = await create_location(world)
    await world.execute(
        LocationLinkUpsertUseCase,
        LocationLinkUpsertArgs(owner=chore, locations_ref_ids=[location.ref_id]),
    )

    result = await world.execute(
        LocationLinkUpsertUseCase,
        LocationLinkUpsertArgs(owner=chore, locations_ref_ids=[]),
    )

    assert result.location_link.locations_ref_ids == []


async def test_a_chore_takes_one_location(world: World) -> None:
    """Only trips go to many places."""
    chore = await a_chore(world)
    big_ben = await create_location(world, "Big Ben")
    bridge = await create_location(world, "Tower Bridge", TOWER_BRIDGE)

    with pytest.raises(InputValidationError, match="multiple locations"):
        await world.execute(
            LocationLinkUpsertUseCase,
            LocationLinkUpsertArgs(
                owner=chore, locations_ref_ids=[big_ben.ref_id, bridge.ref_id]
            ),
        )


async def test_a_location_must_be_in_the_workspace_and_not_archived(
    world: World,
) -> None:
    """A missing, archived or other workspace's location is refused."""
    chore = await a_chore(world)
    archived = await create_location(world, "Old")
    async with world.uow() as uow:
        await uow.get_for(Location).save(
            archived.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    bobs = await create_location(world, "Bob's", as_user=other_user)

    for ref_id in (EntityId("999"), archived.ref_id, bobs.ref_id):
        with pytest.raises(EntityNotFoundError, match="Could not find location"):
            await world.execute(
                LocationLinkUpsertUseCase,
                LocationLinkUpsertArgs(owner=chore, locations_ref_ids=[ref_id]),
            )


async def test_another_user_cannot_locate_the_users_entities(world: World) -> None:
    """Locations are a namespace of one workspace."""
    chore = await a_chore(world)
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    bobs = await create_location(world, "Bob's", as_user=other_user)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            LocationLinkUpsertUseCase,
            LocationLinkUpsertArgs(owner=chore, locations_ref_ids=[bobs.ref_id]),
            as_user=other_user,
        )
