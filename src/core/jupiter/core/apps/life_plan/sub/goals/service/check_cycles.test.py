"""Tests for finding cycles in the tree of goals."""

import dataclasses

import pytest
from jupiter.core.apps.life_plan.sub.goals.root import Goal
from jupiter.core.apps.life_plan.sub.goals.service.check_cycles import (
    GoalCheckCyclesService,
    GoalTreeHasCyclesError,
)
from jupiter.core.apps.life_plan.testing.builders import a_goal, an_aspect
from jupiter.core.testing.world import World


async def test_a_tree_has_no_cycles(world: World) -> None:
    """From the top, or from deep down."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    ten_k = await a_goal(world, health, "Run 10k", parent=marathon)

    async with world.uow() as uow:
        await GoalCheckCyclesService().check_for_cycles(uow, marathon)
        await GoalCheckCyclesService().check_for_cycles(uow, ten_k)


async def test_a_goal_under_its_own_child_is_a_cycle(world: World) -> None:
    """However far down the child is, or under itself."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    ten_k = await a_goal(world, health, "Run 10k", parent=marathon)
    five_k = await a_goal(world, health, "Run 5k", parent=ten_k)
    looped = dataclasses.replace(marathon, parent_goal_ref_id=five_k.ref_id)
    itself = dataclasses.replace(five_k, parent_goal_ref_id=five_k.ref_id)

    async with world.uow() as uow:
        await uow.get_for(Goal).save(looped)
        with pytest.raises(GoalTreeHasCyclesError):
            await GoalCheckCyclesService().check_for_cycles(uow, looped)
        with pytest.raises(GoalTreeHasCyclesError):
            await GoalCheckCyclesService().check_for_cycles(uow, itself)
