"""Tests for how deep an aspect is in the tree."""

from jupiter.core.apps.life_plan.sub.aspects.service.compute_depth_from_root import (
    AspectComputeDepthFromRootService,
)
from jupiter.core.apps.life_plan.testing.builders import an_aspect, the_root_aspect
from jupiter.core.testing.world import World


async def test_the_root_is_at_zero_and_each_child_one_more(world: World) -> None:
    """Counted along the parents."""
    root = await the_root_aspect(world)
    health = await an_aspect(world, "Health")
    sleep = await an_aspect(world, "Sleep", parent=health)

    async with world.uow() as uow:
        service = AspectComputeDepthFromRootService()
        assert await service.do_it(uow, root) == 0
        assert await service.do_it(uow, health) == 1
        assert await service.do_it(uow, sleep) == 2
