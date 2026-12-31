"""Tests for how many levels hang under a goal."""

from jupiter.core.apps.life_plan.sub.goals.service.compute_subtree_height import (
    GoalComputeSubtreeHeightService,
)
from jupiter.core.apps.life_plan.sub.goals.use_case.archive import (
    GoalArchiveArgs,
    GoalArchiveUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import a_goal, an_aspect
from jupiter.core.testing.world import World


async def test_a_leaf_has_none_and_each_level_under_counts_once(world: World) -> None:
    """Along the deepest branch."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    ten_k = await a_goal(world, health, "Run 10k", parent=marathon)
    five_k = await a_goal(world, health, "Run 5k", parent=ten_k)
    await a_goal(world, health, "Stretch", parent=marathon)

    async with world.uow() as uow:
        service = GoalComputeSubtreeHeightService()
        assert await service.do_it(uow, marathon) == 2
        assert await service.do_it(uow, ten_k) == 1
        assert await service.do_it(uow, five_k) == 0


async def test_archived_goals_do_not_count(world: World) -> None:
    """Their children move up when they go."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    ten_k = await a_goal(world, health, "Run 10k", parent=marathon)
    await a_goal(world, health, "Run 5k", parent=ten_k)
    await world.execute(GoalArchiveUseCase, GoalArchiveArgs(ref_id=ten_k.ref_id))

    async with world.uow() as uow:
        assert await GoalComputeSubtreeHeightService().do_it(uow, marathon) == 1
