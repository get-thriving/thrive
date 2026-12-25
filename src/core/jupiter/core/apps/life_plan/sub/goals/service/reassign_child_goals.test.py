"""Tests for handing the children of a goal to its parent."""

from jupiter.core.apps.life_plan.sub.goals.root import Goal
from jupiter.core.apps.life_plan.sub.goals.service.reassign_child_goals import (
    GoalReassignChildGoalsService,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_goal,
    an_aspect,
    the_life_plan,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _reassign(world: World, goal: Goal) -> None:
    async with world.uow() as uow:
        await GoalReassignChildGoalsService().reassign_child_goals(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            await the_life_plan(world),
            goal,
        )


async def _parent_of(world: World, goal: Goal) -> EntityId | None:
    async with world.uow() as uow:
        stored = await uow.get_for(Goal).load_by_id(goal.ref_id, allow_archived=True)
    return stored.parent_goal_ref_id


async def test_the_children_move_up_to_the_grandparent(world: World) -> None:
    """Only the direct ones; theirs stay where they are."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    ten_k = await a_goal(world, health, "Run 10k", parent=marathon)
    five_k = await a_goal(world, health, "Run 5k", parent=ten_k)
    intervals = await a_goal(world, health, "Intervals", parent=ten_k)
    tempo = await a_goal(world, health, "Tempo runs", parent=five_k)

    await _reassign(world, ten_k)

    assert await _parent_of(world, five_k) == marathon.ref_id
    assert await _parent_of(world, intervals) == marathon.ref_id
    assert await _parent_of(world, tempo) == five_k.ref_id
    assert await _parent_of(world, ten_k) == marathon.ref_id


async def test_the_children_of_a_top_goal_become_top_goals(world: World) -> None:
    """With no parent at all."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    ten_k = await a_goal(world, health, "Run 10k", parent=marathon)

    await _reassign(world, marathon)

    assert await _parent_of(world, ten_k) is None
