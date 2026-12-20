"""Tests for finding cycles in the tree of aspects."""

import dataclasses

import pytest
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.life_plan.sub.aspects.service.check_cycles import (
    AspectCheckCyclesService,
    AspectTreeHasCyclesError,
)
from jupiter.core.apps.life_plan.testing.builders import an_aspect, the_root_aspect
from jupiter.core.testing.world import World


async def test_a_tree_has_no_cycles(world: World) -> None:
    """From the root, or from deep down."""
    health = await an_aspect(world, "Health")
    sleep = await an_aspect(world, "Sleep", parent=health)

    async with world.uow() as uow:
        await AspectCheckCyclesService().check_for_cycles(
            uow, await the_root_aspect(world)
        )
        await AspectCheckCyclesService().check_for_cycles(uow, sleep)


async def test_an_aspect_under_its_own_child_is_a_cycle(world: World) -> None:
    """However far down the child is."""
    health = await an_aspect(world, "Health")
    sleep = await an_aspect(world, "Sleep", parent=health)
    naps = await an_aspect(world, "Naps", parent=sleep)
    looped = dataclasses.replace(health, parent_aspect_ref_id=naps.ref_id)

    async with world.uow() as uow:
        await uow.get_for(Aspect).save(looped)
        with pytest.raises(AspectTreeHasCyclesError):
            await AspectCheckCyclesService().check_for_cycles(uow, looped)
