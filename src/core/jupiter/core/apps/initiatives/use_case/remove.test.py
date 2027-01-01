"""Tests for removing an initiative."""

import pytest
from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.testing.builders import (
    an_initiative,
    initiative_link,
)
from jupiter.core.apps.initiatives.use_case.remove import (
    InitiativeRemoveArgs,
    InitiativeRemoveUseCase,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_an_initiative_is_removed_with_all_it_owns(world: World) -> None:
    """Its tags, contacts, location and note."""
    initiative = await an_initiative(world)
    await dress_up(world, initiative_link(initiative))

    await world.execute(
        InitiativeRemoveUseCase, InitiativeRemoveArgs(ref_id=initiative.ref_id)
    )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(Initiative).load_by_id(
                initiative.ref_id, allow_archived=True
            )
    left = await what_hangs_off(world, initiative_link(initiative))
    for kind in ("tag_links", "contact_links", "location_links", "notes"):
        assert left[kind] == [], kind


async def test_a_stranger_cannot_remove_it(world: World) -> None:
    """It is its owner's alone."""
    bob = await another_user(world)
    initiative = await an_initiative(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            InitiativeRemoveUseCase,
            InitiativeRemoveArgs(ref_id=initiative.ref_id),
            as_user=bob,
        )
