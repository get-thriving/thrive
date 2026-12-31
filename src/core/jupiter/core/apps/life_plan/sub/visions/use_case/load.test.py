"""Tests for loading a vision."""

import pytest
from jupiter.core.apps.life_plan.sub.visions.root import Vision
from jupiter.core.apps.life_plan.sub.visions.use_case.archive import (
    VisionArchiveArgs,
    VisionArchiveUseCase,
)
from jupiter.core.apps.life_plan.sub.visions.use_case.load import (
    VisionLoadArgs,
    VisionLoadResult,
    VisionLoadUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import an_active_vision
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


async def _load(
    world: World,
    vision: Vision,
    *,
    allow_archived: bool | None = None,
    as_user: EntityId | None = None,
) -> VisionLoadResult:
    return await world.execute(
        VisionLoadUseCase,
        VisionLoadArgs(ref_id=vision.ref_id, allow_archived=allow_archived),
        as_user=as_user,
    )


async def test_a_vision_comes_with_what_it_says(world: World) -> None:
    """Its note."""
    vision = await an_active_vision(world, "Live well")

    result = await _load(world, vision)

    assert result.vision.ref_id == vision.ref_id
    assert result.note.flatten_contents() == "Live well"


async def test_an_archived_vision_only_when_asked(world: World) -> None:
    """Otherwise it is not found."""
    vision = await an_active_vision(world, "Live well")
    await world.execute(VisionArchiveUseCase, VisionArchiveArgs(ref_id=vision.ref_id))

    with pytest.raises(EntityNotFoundError):
        await _load(world, vision)
    result = await _load(world, vision, allow_archived=True)
    assert result.vision.archived
    assert result.note.archived


async def test_another_user_cannot_load_it(world: World) -> None:
    """It is not theirs."""
    bob = await another_user(world, "Bob")
    vision = await an_active_vision(world, "Live well")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, vision, as_user=bob)


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    vision = await an_active_vision(world, "Live well")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _load(world, vision)
