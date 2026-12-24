"""Tests for changing a goal."""

import pytest
from jupiter.core.apps.life_plan.sub.goals.name import GoalName
from jupiter.core.apps.life_plan.sub.goals.root import MAX_GOAL_DEPTH_FROM_ROOT, Goal
from jupiter.core.apps.life_plan.sub.goals.use_case.update import (
    GoalUpdateArgs,
    GoalUpdateResult,
    GoalUpdateUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import a_goal, an_aspect
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError

_KEEP = object()


async def _update(
    world: World,
    goal: Goal,
    *,
    name: str | None = None,
    aspect_ref_id: EntityId | None = None,
    parent: Goal | None | object = _KEEP,
    as_user: EntityId | None = None,
) -> GoalUpdateResult:
    return await world.execute(
        GoalUpdateUseCase,
        GoalUpdateArgs(
            ref_id=goal.ref_id,
            name=(
                UpdateAction.change_to(GoalName(name))
                if name
                else UpdateAction.do_nothing()
            ),
            aspect_ref_id=(
                UpdateAction.change_to(aspect_ref_id)
                if aspect_ref_id
                else UpdateAction.do_nothing()
            ),
            parent_goal_ref_id=(
                UpdateAction.do_nothing()
                if parent is _KEEP
                else UpdateAction.change_to(
                    parent.ref_id if isinstance(parent, Goal) else None
                )
            ),
        ),
        as_user=as_user,
    )


async def _stored(world: World, goal: Goal) -> Goal:
    async with world.uow() as uow:
        return await uow.get_for(Goal).load_by_id(goal.ref_id)


async def test_a_goal_is_renamed_and_moved(world: World) -> None:
    """To another aspect, under another goal, or to the top."""
    health = await an_aspect(world, "Health")
    work = await an_aspect(world, "Work")
    marathon = await a_goal(world, health, "Run a marathon")
    promotion = await a_goal(world, work, "Get promoted")
    ten_k = await a_goal(world, health, "Run 10k", parent=marathon)

    moved = await _update(
        world, ten_k, name="Lead a team", aspect_ref_id=work.ref_id, parent=promotion
    )
    topped = await _update(world, ten_k, parent=None)

    assert str(moved.updated_goal.name) == "Lead a team"
    assert moved.updated_goal.aspect_ref_id == work.ref_id
    assert moved.updated_goal.parent_goal_ref_id == promotion.ref_id
    assert topped.updated_goal.parent_goal_ref_id is None
    assert str(topped.updated_goal.name) == "Lead a team"
    assert (await _stored(world, ten_k)).parent_goal_ref_id is None


async def test_a_goal_cannot_go_under_itself_or_its_children(world: World) -> None:
    """Nothing is changed."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    ten_k = await a_goal(world, health, "Run 10k", parent=marathon)
    five_k = await a_goal(world, health, "Run 5k", parent=ten_k)

    with pytest.raises(InputValidationError):
        await _update(world, marathon, parent=five_k)
    with pytest.raises(InputValidationError):
        await _update(world, marathon, parent=marathon)

    assert (await _stored(world, marathon)).parent_goal_ref_id is None


async def test_a_goal_cannot_be_moved_too_deep(world: World) -> None:
    """Under the deepest goal there can be."""
    health = await an_aspect(world, "Health")
    parent = None
    for depth in range(MAX_GOAL_DEPTH_FROM_ROOT):
        parent = await a_goal(world, health, f"Level {depth}", parent=parent)
    loose = await a_goal(world, health, "Loose")

    with pytest.raises(InputValidationError):
        await _update(world, loose, parent=parent)
    assert (await _stored(world, loose)).parent_goal_ref_id is None


async def test_what_is_under_a_goal_moves_with_it(world: World) -> None:
    """So it must fit under the new parent too."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    ten_k = await a_goal(world, health, "Run 10k", parent=marathon)
    levels = []
    parent = None
    for depth in range(MAX_GOAL_DEPTH_FROM_ROOT - 1):
        parent = await a_goal(world, health, f"Level {depth}", parent=parent)
        levels.append(parent)

    with pytest.raises(InputValidationError, match="deeper"):
        await _update(world, marathon, parent=levels[-1])
    await _update(world, marathon, parent=levels[-2])

    assert (await _stored(world, marathon)).parent_goal_ref_id == levels[-2].ref_id
    assert (await _stored(world, ten_k)).parent_goal_ref_id == marathon.ref_id


async def test_only_the_owner_changes_a_goal(world: World) -> None:
    """Nor can they move it to someone else's aspect or goal."""
    bob = await another_user(world, "Bob", "bob@example.com")
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    reading = await an_aspect(world, "Reading", as_user=bob)
    classics = await a_goal(world, reading, "Read the classics", as_user=bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, marathon, name="Mine", as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, marathon, aspect_ref_id=reading.ref_id)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, marathon, parent=classics)


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _update(world, marathon, name="Run a half marathon")


async def test_a_goal_under_another_is_renamed_where_it_is(world: World) -> None:
    """Its parent stays."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    ten_k = await a_goal(world, health, "Run 10k", parent=marathon)

    await _update(world, ten_k, name="Run 12k")

    stored = await _stored(world, ten_k)
    assert str(stored.name) == "Run 12k"
    assert stored.parent_goal_ref_id == marathon.ref_id
