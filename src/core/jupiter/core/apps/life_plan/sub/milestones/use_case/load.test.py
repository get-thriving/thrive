"""Tests for loading a milestone."""

import pytest
from jupiter.core.apps.life_plan.sub.milestones.root import Milestone
from jupiter.core.apps.life_plan.sub.milestones.use_case.archive import (
    MilestoneArchiveArgs,
    MilestoneArchiveUseCase,
)
from jupiter.core.apps.life_plan.sub.milestones.use_case.load import (
    MilestoneLoadArgs,
    MilestoneLoadResult,
    MilestoneLoadUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import a_milestone, an_aspect
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, link_to
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


async def _load(
    world: World,
    milestone: Milestone,
    *,
    allow_archived: bool | None = None,
    as_user: EntityId | None = None,
) -> MilestoneLoadResult:
    return await world.execute(
        MilestoneLoadUseCase,
        MilestoneLoadArgs(ref_id=milestone.ref_id, allow_archived=allow_archived),
        as_user=as_user,
    )


async def test_a_milestone_comes_with_its_note_and_tags(world: World) -> None:
    """None of either when it has none."""
    health = await an_aspect(world, "Health")
    graduation = await a_milestone(world, health, "Graduation")
    wedding = await a_milestone(world, health, "Wedding")
    await dress_up(world, link_to(graduation), contact=False, location=False)

    dressed = await _load(world, graduation)
    bare = await _load(world, wedding)

    assert dressed.milestone.ref_id == graduation.ref_id
    assert dressed.note is not None
    assert [str(t.name) for t in dressed.tags] == ["home"]
    assert bare.note is None
    assert bare.tags == []


async def test_an_archived_milestone_only_when_asked(world: World) -> None:
    """Otherwise it is not found."""
    health = await an_aspect(world, "Health")
    graduation = await a_milestone(world, health, "Graduation")
    await world.execute(
        MilestoneArchiveUseCase, MilestoneArchiveArgs(ref_id=graduation.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await _load(world, graduation)
    assert (await _load(world, graduation, allow_archived=True)).milestone.archived


async def test_another_user_cannot_load_it(world: World) -> None:
    """It is not theirs."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")
    graduation = await a_milestone(world, health, "Graduation")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, graduation, as_user=bob)


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    health = await an_aspect(world, "Health")
    graduation = await a_milestone(world, health, "Graduation")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _load(world, graduation)
