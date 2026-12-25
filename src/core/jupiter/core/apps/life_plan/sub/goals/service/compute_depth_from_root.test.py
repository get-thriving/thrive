"""Tests for how deep a goal is in the tree."""

from jupiter.core.apps.life_plan.sub.goals.service.compute_depth_from_root import (
    GoalComputeDepthFromRootService,
)
from jupiter.core.apps.life_plan.testing.builders import a_goal, an_aspect
from jupiter.core.testing.world import World


async def test_a_top_goal_is_at_zero_and_each_child_one_more(world: World) -> None:
    """Counted along the parents."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    ten_k = await a_goal(world, health, "Run 10k", parent=marathon)
    five_k = await a_goal(world, health, "Run 5k", parent=ten_k)

    async with world.uow() as uow:
        service = GoalComputeDepthFromRootService()
        assert await service.do_it(uow, marathon) == 0
        assert await service.do_it(uow, ten_k) == 1
        assert await service.do_it(uow, five_k) == 2
