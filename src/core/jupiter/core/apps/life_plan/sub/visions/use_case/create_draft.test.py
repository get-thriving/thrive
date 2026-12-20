"""Tests for drafting a vision."""

import pytest
from jupiter.core.apps.life_plan.sub.visions.status import VisionStatus
from jupiter.core.apps.life_plan.sub.visions.use_case.create_draft import (
    VisionCreateDraftArgs,
    VisionCreateDraftResult,
    VisionCreateDraftUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import (
    an_active_vision,
    the_life_plan,
    write_the_vision,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError


async def _draft(
    world: World, *, as_user: EntityId | None = None
) -> VisionCreateDraftResult:
    return await world.execute(
        VisionCreateDraftUseCase, VisionCreateDraftArgs(), as_user=as_user
    )


async def test_a_first_draft_starts_empty(world: World) -> None:
    """A draft of the life plan, named for the day."""
    result = await _draft(world)

    assert result.vision.status == VisionStatus.DRAFT
    assert result.vision.life_plan.ref_id == (await the_life_plan(world)).ref_id
    assert str(result.vision.name) == "Vision for 2026-06-15"
    assert result.note.content == []
    assert result.note.owner.ref_id == result.vision.ref_id


async def test_there_is_only_ever_one_draft(world: World) -> None:
    """Drafting again gives back the one there is, as written."""
    first = await _draft(world)
    await write_the_vision(world, first.note, "Travel more")

    again = await _draft(world)

    assert again.vision.ref_id == first.vision.ref_id
    assert again.note.flatten_contents() == "Travel more"


async def test_a_draft_starts_from_the_active_vision(world: World) -> None:
    """With what it says, as a vision of its own."""
    active = await an_active_vision(world, "Live well")

    result = await _draft(world)

    assert result.vision.ref_id != active.ref_id
    assert result.vision.status == VisionStatus.DRAFT
    assert result.note.flatten_contents() == "Live well"


async def test_each_user_drafts_their_own(world: World) -> None:
    """In their own life plan."""
    bob = await another_user(world, "Bob")
    mine = await _draft(world)

    bobs = await _draft(world, as_user=bob)

    assert bobs.vision.ref_id != mine.vision.ref_id
    assert bobs.vision.life_plan.ref_id != mine.vision.life_plan.ref_id


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _draft(world)
