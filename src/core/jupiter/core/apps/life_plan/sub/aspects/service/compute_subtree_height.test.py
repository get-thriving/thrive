"""Tests for how many levels hang under an aspect."""

from jupiter.core.apps.life_plan.sub.aspects.service.compute_subtree_height import (
    AspectComputeSubtreeHeightService,
)
from jupiter.core.apps.life_plan.sub.aspects.use_case.archive import (
    AspectArchiveArgs,
    AspectArchiveUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import an_aspect, load_aspect
from jupiter.core.testing.world import World


async def test_a_leaf_has_none_and_each_level_under_counts_once(world: World) -> None:
    """Along the deepest branch."""
    health = await an_aspect(world, "Health")
    sleep = await an_aspect(world, "Sleep", parent=health)
    naps = await an_aspect(world, "Naps", parent=sleep)
    await an_aspect(world, "Food", parent=health)

    async with world.uow() as uow:
        service = AspectComputeSubtreeHeightService()
        assert await service.do_it(uow, health) == 2
        assert await service.do_it(uow, sleep) == 1
        assert await service.do_it(uow, naps) == 0


async def test_archived_aspects_do_not_count(world: World) -> None:
    """They do not move."""
    health = await an_aspect(world, "Health")
    sleep = await an_aspect(world, "Sleep", parent=health)
    await world.execute(AspectArchiveUseCase, AspectArchiveArgs(ref_id=sleep.ref_id))

    async with world.uow() as uow:
        height = await AspectComputeSubtreeHeightService().do_it(
            uow, await load_aspect(world, health)
        )
    assert height == 0
