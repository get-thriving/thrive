"""Tests for creating a goal."""

import pytest
from jupiter.core.apps.life_plan.sub.goals.name import GoalName
from jupiter.core.apps.life_plan.sub.goals.root import MAX_GOAL_DEPTH_FROM_ROOT, Goal
from jupiter.core.apps.life_plan.sub.goals.use_case.create import (
    GoalCreateArgs,
    GoalCreateUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_goal,
    an_aspect,
    the_life_plan,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def _goals(world: World) -> list[Goal]:
    life_plan = await the_life_plan(world)
    async with world.uow() as uow:
        return await uow.get_for(Goal).find_all(life_plan.ref_id)


async def test_a_goal_is_made_for_an_aspect(world: World) -> None:
    """At the top, or under another goal."""
    health = await an_aspect(world, "Health")

    marathon = await a_goal(world, health, "Run a marathon")
    ten_k = await a_goal(world, health, "Run 10k", parent=marathon)

    life_plan = await the_life_plan(world)
    assert marathon.life_plan.ref_id == life_plan.ref_id
    assert marathon.name == GoalName("Run a marathon")
    assert marathon.aspect_ref_id == health.ref_id
    assert marathon.parent_goal_ref_id is None
    assert ten_k.parent_goal_ref_id == marathon.ref_id
    assert {g.ref_id for g in await _goals(world)} == {marathon.ref_id, ten_k.ref_id}


async def test_goals_go_only_so_deep(world: World) -> None:
    """A chain as long as allowed, and not one more."""
    health = await an_aspect(world, "Health")
    parent = None
    for depth in range(MAX_GOAL_DEPTH_FROM_ROOT):
        parent = await a_goal(world, health, f"Level {depth}", parent=parent)

    with pytest.raises(InputValidationError):
        await a_goal(world, health, "Too deep", parent=parent)
    assert len(await _goals(world)) == MAX_GOAL_DEPTH_FROM_ROOT


async def test_the_aspect_and_parent_must_be_ones_own(world: World) -> None:
    """Another user's are refused."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    reading = await an_aspect(world, "Reading", as_user=bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await a_goal(world, health, "Mine", as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            GoalCreateUseCase,
            GoalCreateArgs(
                name=GoalName("Mine"),
                aspect_ref_id=reading.ref_id,
                parent_goal_ref_id=marathon.ref_id,
            ),
            as_user=bob,
        )


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    health = await an_aspect(world, "Health")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await a_goal(world, health, "Run a marathon")
