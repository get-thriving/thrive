"""Tests for making a draft the active vision."""

import pytest
from jupiter.core.apps.life_plan.sub.visions.root import Vision
from jupiter.core.apps.life_plan.sub.visions.status import VisionStatus
from jupiter.core.apps.life_plan.sub.visions.use_case.mark_draft_as_active import (
    VisionMarkDraftAsActiveArgs,
    VisionMarkDraftAsActiveUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import a_vision, an_active_vision
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def _activate(
    world: World, vision: Vision, *, as_user: EntityId | None = None
) -> None:
    await world.execute(
        VisionMarkDraftAsActiveUseCase,
        VisionMarkDraftAsActiveArgs(ref_id=vision.ref_id),
        as_user=as_user,
    )


async def _status(world: World, vision: Vision) -> VisionStatus:
    async with world.uow() as uow:
        return (await uow.get_for(Vision).load_by_id(vision.ref_id)).status


async def test_the_draft_becomes_active_and_the_active_one_old(world: World) -> None:
    """There is only one active vision."""
    first = await an_active_vision(world, "Live well")
    draft = await a_vision(world)

    await _activate(world, draft)

    assert await _status(world, draft) == VisionStatus.ACTIVE
    assert await _status(world, first) == VisionStatus.OLD


async def test_only_a_draft_can_be_made_active(world: World) -> None:
    """Not the active one, nor an old one."""
    first = await an_active_vision(world, "Live well")
    await an_active_vision(world, "Live better")

    with pytest.raises(InputValidationError):
        await _activate(world, first)
    assert await _status(world, first) == VisionStatus.OLD


async def test_only_the_owner_makes_a_draft_active(world: World) -> None:
    """Another user is refused."""
    bob = await another_user(world, "Bob")
    draft = await a_vision(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _activate(world, draft, as_user=bob)
    assert await _status(world, draft) == VisionStatus.DRAFT


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    draft = await a_vision(world)
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _activate(world, draft)
