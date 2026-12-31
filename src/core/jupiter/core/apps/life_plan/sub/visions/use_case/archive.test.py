"""Tests for archiving a vision."""

import pytest
from jupiter.core.apps.life_plan.sub.visions.root import Vision
from jupiter.core.apps.life_plan.sub.visions.use_case.archive import (
    VisionArchiveArgs,
    VisionArchiveUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import an_active_vision
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, link_to
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


async def _archive(
    world: World, vision: Vision, *, as_user: EntityId | None = None
) -> None:
    await world.execute(
        VisionArchiveUseCase, VisionArchiveArgs(ref_id=vision.ref_id), as_user=as_user
    )


async def _stored(world: World, vision: Vision) -> Vision | None:
    async with world.uow() as uow:
        try:
            return await uow.get_for(Vision).load_by_id(
                vision.ref_id, allow_archived=True
            )
        except EntityNotFoundError:
            return None


async def test_a_vision_goes_with_its_note(world: World) -> None:
    """Even the active one."""
    vision = await an_active_vision(world, "Live well")

    await _archive(world, vision)

    stored = await _stored(world, vision)
    assert stored is not None
    assert stored.archived
    assert (await what_hangs_off(world, link_to(vision)))["notes"] == [True]


async def test_only_the_owner_archives_a_vision(world: World) -> None:
    """Another user is refused."""
    bob = await another_user(world, "Bob")
    vision = await an_active_vision(world, "Live well")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _archive(world, vision, as_user=bob)

    stored = await _stored(world, vision)
    assert stored is not None
    assert not stored.archived


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    vision = await an_active_vision(world, "Live well")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _archive(world, vision)
