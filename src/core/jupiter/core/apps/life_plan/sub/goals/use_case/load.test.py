"""Tests for loading a goal."""

import pytest
from jupiter.core.apps.life_plan.sub.goals.root import Goal
from jupiter.core.apps.life_plan.sub.goals.use_case.archive import (
    GoalArchiveArgs,
    GoalArchiveUseCase,
)
from jupiter.core.apps.life_plan.sub.goals.use_case.load import (
    GoalLoadArgs,
    GoalLoadResult,
    GoalLoadUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import a_goal, an_aspect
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
    goal: Goal,
    *,
    allow_archived: bool | None = None,
    as_user: EntityId | None = None,
) -> GoalLoadResult:
    return await world.execute(
        GoalLoadUseCase,
        GoalLoadArgs(ref_id=goal.ref_id, allow_archived=allow_archived),
        as_user=as_user,
    )


async def test_a_goal_comes_with_its_note_and_tags(world: World) -> None:
    """None of either when it has none."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    spanish = await a_goal(world, health, "Learn Spanish")
    await dress_up(world, link_to(marathon), contact=False, location=False)

    dressed = await _load(world, marathon)
    bare = await _load(world, spanish)

    assert dressed.goal.ref_id == marathon.ref_id
    assert dressed.note is not None
    assert [str(t.name) for t in dressed.tags] == ["home"]
    assert bare.note is None
    assert bare.tags == []


async def test_an_archived_goal_only_when_asked(world: World) -> None:
    """Otherwise it is not found."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    await world.execute(GoalArchiveUseCase, GoalArchiveArgs(ref_id=marathon.ref_id))

    with pytest.raises(EntityNotFoundError):
        await _load(world, marathon)
    assert (await _load(world, marathon, allow_archived=True)).goal.archived


async def test_another_user_cannot_load_it(world: World) -> None:
    """It is not theirs."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, marathon, as_user=bob)


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _load(world, marathon)
