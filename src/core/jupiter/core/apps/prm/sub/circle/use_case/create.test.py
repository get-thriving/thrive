"""Tests for creating a circle."""

import pytest
from jupiter.core.apps.prm.testing.builders import a_circle, circle_link, the_prm
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import status_of
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_circle_is_made_in_ones_prm(world: World) -> None:
    """Owned by whoever made it."""
    friends = await a_circle(world)

    status = await status_of(world, circle_link(friends), world.user_ref_id)
    assert friends.prm.ref_id == (await the_prm(world)).ref_id
    assert str(friends.name) == "Friends"
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_the_prm_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await world.set_workspace_feature(WorkspaceFeature.PRM, False)

    with pytest.raises(UnavailableForContextError):
        await a_circle(world)
