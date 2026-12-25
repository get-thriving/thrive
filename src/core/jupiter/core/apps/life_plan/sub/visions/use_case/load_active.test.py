"""Tests for loading the active vision."""

import pytest
from jupiter.core.apps.life_plan.sub.visions.use_case.load_active import (
    VisionLoadActiveArgs,
    VisionLoadActiveResult,
    VisionLoadActiveUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import a_vision, an_active_vision
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError


async def _load_active(
    world: World, *, as_user: EntityId | None = None
) -> VisionLoadActiveResult:
    return await world.execute(
        VisionLoadActiveUseCase, VisionLoadActiveArgs(), as_user=as_user
    )


async def test_nothing_while_there_is_only_a_draft(world: World) -> None:
    """Or nothing at all."""
    assert await _load_active(world) == VisionLoadActiveResult(vision=None, note=None)
    await a_vision(world)

    result = await _load_active(world)

    assert result.vision is None
    assert result.note is None


async def test_the_active_vision_comes_with_what_it_says(world: World) -> None:
    """The latest one made active."""
    await an_active_vision(world, "Live well")
    latest = await an_active_vision(world, "Live better")
    await a_vision(world)

    result = await _load_active(world)

    assert result.vision is not None
    assert result.vision.ref_id == latest.ref_id
    assert result.note is not None
    assert result.note.flatten_contents() == "Live better"


async def test_another_user_sees_only_their_own(world: World) -> None:
    """Which they may not have."""
    bob = await another_user(world, "Bob")
    await an_active_vision(world, "Live well")

    assert (await _load_active(world, as_user=bob)).vision is None


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _load_active(world)
