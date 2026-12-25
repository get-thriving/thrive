"""What the life plan repositories do, on each backend. See ADR 0027."""

import pytest
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect, AspectRepository
from jupiter.core.apps.life_plan.testing.builders import (
    an_aspect,
    the_life_plan,
    the_root_aspect,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


async def repository_is(world: World, aspects: type) -> None:
    """The storage hands out the aspect repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get_for(Aspect), aspects)
        assert isinstance(uow.get(AspectRepository), aspects)


async def the_root_aspect_is_the_one_with_no_parent(world: World) -> None:
    """Among all the aspects of the life plan."""
    root = await the_root_aspect(world)
    health = await an_aspect(world, "Health")
    await an_aspect(world, "Sleep", parent=health)
    life_plan = await the_life_plan(world)

    async with world.uow() as uow:
        loaded = await uow.get(AspectRepository).load_root_aspect(life_plan.ref_id)

    assert loaded.ref_id == root.ref_id
    assert loaded.parent_aspect_ref_id is None


async def a_life_plan_with_no_root_aspect_is_not_found(world: World) -> None:
    """A life plan that is not there has none."""
    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get(AspectRepository).load_root_aspect(EntityId("9999"))
