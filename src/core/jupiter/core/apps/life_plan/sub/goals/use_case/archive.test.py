"""Tests for archiving a goal."""

import pytest
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.life_plan.sub.goals.root import Goal
from jupiter.core.apps.life_plan.sub.goals.use_case.archive import (
    GoalArchiveArgs,
    GoalArchiveUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import a_goal, an_aspect
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, link_to
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


async def _archive(
    world: World, goal: Goal, *, as_user: EntityId | None = None
) -> None:
    await world.execute(
        GoalArchiveUseCase, GoalArchiveArgs(ref_id=goal.ref_id), as_user=as_user
    )


async def _stored(world: World, goal: Goal) -> Goal | None:
    async with world.uow() as uow:
        try:
            return await uow.get_for(Goal).load_by_id(goal.ref_id, allow_archived=True)
        except EntityNotFoundError:
            return None


async def test_a_goal_goes_and_what_was_under_it_stays(world: World) -> None:
    """Its children move up, what was linked keeps its aspect; what hangs off goes."""
    health = await an_aspect(world, "Health")
    fitness = await a_goal(world, health, "Get fit")
    marathon = await a_goal(world, health, "Run a marathon", parent=fitness)
    ten_k = await a_goal(world, health, "Run 10k", parent=marathon)
    big_plan = await a_big_plan(
        world, "Train", aspect_ref_id=health.ref_id, goal_ref_id=marathon.ref_id
    )
    await dress_up(world, link_to(marathon), contact=False, location=False)

    await _archive(world, marathon)

    async with world.uow() as uow:
        stored_big_plan = await uow.get_for(BigPlan).load_by_id(big_plan.ref_id)
    assert stored_big_plan.goal_ref_id is None
    assert stored_big_plan.aspect_ref_id == health.ref_id
    stored_ten_k = await _stored(world, ten_k)
    assert stored_ten_k is not None
    assert stored_ten_k.parent_goal_ref_id == fitness.ref_id
    stored = await _stored(world, marathon)
    assert stored is not None
    assert stored.archived
    hanging = await what_hangs_off(world, link_to(marathon))
    assert hanging["notes"] == [True]
    assert hanging["tag_links"] == [True]


async def test_only_the_owner_archives_a_goal(world: World) -> None:
    """Another user is refused."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _archive(world, marathon, as_user=bob)

    stored = await _stored(world, marathon)
    assert stored is not None
    assert not stored.archived


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _archive(world, marathon)
