"""Tests for giving the children of an aspect to its parent."""

import pytest
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.life_plan.sub.aspects.service.reassign_child_aspects import (
    AspectReassignChildAspectsService,
)
from jupiter.core.apps.life_plan.sub.aspects.use_case.archive import (
    AspectArchiveArgs,
    AspectArchiveUseCase,
)
from jupiter.core.apps.life_plan.sub.aspects.use_case.reoder_children import (
    AspectReorderChildrenArgs,
    AspectReorderChildrenUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import (
    an_aspect,
    load_aspect,
    the_life_plan,
    the_root_aspect,
)
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def test_the_children_take_the_place_of_their_parent(world: World) -> None:
    """In their own order, among the parent's siblings; archived ones too, out of order."""
    work = await an_aspect(world, "Work")
    health = await an_aspect(world, "Health")
    family = await an_aspect(world, "Family")
    sleep = await an_aspect(world, "Sleep", parent=health)
    food = await an_aspect(world, "Food", parent=health)
    old = await an_aspect(world, "Old", parent=health)
    await world.execute(
        AspectReorderChildrenUseCase,
        AspectReorderChildrenArgs(
            ref_id=health.ref_id,
            new_order_of_child_aspects=[food.ref_id, sleep.ref_id, old.ref_id],
        ),
    )
    await world.execute(AspectArchiveUseCase, AspectArchiveArgs(ref_id=old.ref_id))
    health = await load_aspect(world, health)

    async with world.uow() as uow:
        await AspectReassignChildAspectsService().reassign_child_aspects(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            await the_life_plan(world),
            health,
        )

    root = await the_root_aspect(world)
    assert root.order_of_child_aspects == [
        work.ref_id,
        food.ref_id,
        sleep.ref_id,
        family.ref_id,
    ]
    for child in (sleep, food, old):
        assert (await load_aspect(world, child)).parent_aspect_ref_id == root.ref_id


async def test_the_root_has_no_parent_to_give_them_to(world: World) -> None:
    """It is refused."""
    root = await the_root_aspect(world)

    async with world.uow() as uow:
        with pytest.raises(InputValidationError):
            await AspectReassignChildAspectsService().reassign_child_aspects(
                world.domain_context(),
                uow,
                NoOpProgressReporter(),
                await the_life_plan(world),
                root,
            )


async def test_children_of_an_aspect_missing_from_the_order_go_last(
    world: World,
) -> None:
    """As in an order from before orders were kept."""
    work = await an_aspect(world, "Work")
    health = await an_aspect(world, "Health")
    sleep = await an_aspect(world, "Sleep", parent=health)
    root = await the_root_aspect(world)
    async with world.uow() as uow:
        await uow.get_for(Aspect).save(
            root.reorder_child_aspects(world.domain_context(), [work.ref_id])
        )
    health = await load_aspect(world, health)

    async with world.uow() as uow:
        await AspectReassignChildAspectsService().reassign_child_aspects(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            await the_life_plan(world),
            health,
        )

    root = await the_root_aspect(world)
    assert root.order_of_child_aspects == [work.ref_id, sleep.ref_id]
