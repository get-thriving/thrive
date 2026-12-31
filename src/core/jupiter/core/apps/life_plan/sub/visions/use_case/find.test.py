"""Tests for finding the visions of a life plan."""

import pytest
from jupiter.core.apps.life_plan.sub.visions.use_case.archive import (
    VisionArchiveArgs,
    VisionArchiveUseCase,
)
from jupiter.core.apps.life_plan.sub.visions.use_case.find import (
    VisionFindArgs,
    VisionFindResult,
    VisionFindUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import a_vision, an_active_vision
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError


async def _find(
    world: World,
    *,
    include_notes: bool | None = None,
    filter_ref_ids: list[EntityId] | None = None,
    as_user: EntityId | None = None,
) -> VisionFindResult:
    return await world.execute(
        VisionFindUseCase,
        VisionFindArgs(include_notes=include_notes, filter_ref_ids=filter_ref_ids),
        as_user=as_user,
    )


async def test_the_live_visions_are_found(world: World) -> None:
    """Never archived ones; only those asked for; notes when asked."""
    old = await an_active_vision(world, "Live well")
    active = await an_active_vision(world, "Live better")
    gone = await an_active_vision(world, "Live best")
    await world.execute(VisionArchiveUseCase, VisionArchiveArgs(ref_id=gone.ref_id))
    draft = await a_vision(world)

    everything = await _find(world)
    some = await _find(
        world, filter_ref_ids=[active.ref_id, gone.ref_id], include_notes=True
    )

    assert {e.vision.ref_id for e in everything.entries} == {
        old.ref_id,
        active.ref_id,
        draft.ref_id,
    }
    assert all(e.note is None for e in everything.entries)
    assert [e.vision.ref_id for e in some.entries] == [active.ref_id]
    note = some.entries[0].note
    assert note is not None
    assert note.flatten_contents() == "Live better"


async def test_another_user_finds_only_their_own(world: World) -> None:
    """Even when they name the visions of others."""
    bob = await another_user(world, "Bob")
    mine = await a_vision(world)
    bobs = await a_vision(world, as_user=bob)

    result = await _find(world, as_user=bob)
    named = await _find(world, filter_ref_ids=[mine.ref_id], as_user=bob)

    assert [e.vision.ref_id for e in result.entries] == [bobs.ref_id]
    assert named.entries == []


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _find(world)
