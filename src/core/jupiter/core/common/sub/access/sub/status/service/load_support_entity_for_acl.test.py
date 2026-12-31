"""Tests for loading a support entity of the caller's workspace."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.sub.status.service.load_support_entity_for_acl import (
    LoadSupportEntityForAclService,
)
from jupiter.core.common.sub.locations.root import LocationDomain
from jupiter.core.common.sub.locations.sub.location.root import Location
from jupiter.core.common.sub.locations.testing.builders import create_location
from jupiter.core.testing.world import World, concept_registry
from jupiter.framework.base.entity_id import EntityId


async def _load(
    world: World, ref_id: EntityId, workspace: EntityId
) -> tuple[LocationDomain, Location]:
    async with world.uow() as uow:
        return await LoadSupportEntityForAclService(concept_registry()).do_it(
            uow, LocationDomain, Location, ref_id, workspace
        )


async def test_a_support_entity_of_the_workspace_is_loaded(world: World) -> None:
    """With the trunk it is in."""
    location = await create_location(world)

    domain, loaded = await _load(world, location.ref_id, world.workspace_ref_id)

    assert loaded.ref_id == location.ref_id
    assert loaded.parent_ref_id == domain.ref_id


async def test_one_of_another_workspace_is_refused(world: World) -> None:
    """It is not shared."""
    _, bobs_workspace = await world.sign_up(EmailAddress("bob@example.com"))
    location = await create_location(world)

    with pytest.raises(UserNotAllowedAccessToEntityError, match="does not belong"):
        await _load(world, location.ref_id, bobs_workspace)
