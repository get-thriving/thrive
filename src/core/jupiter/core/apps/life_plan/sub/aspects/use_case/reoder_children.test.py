"""Tests for putting the children of an aspect in order."""

import pytest
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.life_plan.sub.aspects.use_case.archive import (
    AspectArchiveArgs,
    AspectArchiveUseCase,
)
from jupiter.core.apps.life_plan.sub.aspects.use_case.reoder_children import (
    AspectReorderChildrenArgs,
    AspectReorderChildrenUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import an_aspect, load_aspect
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


async def _reorder(
    world: World, aspect: Aspect, *order: EntityId, as_user: EntityId | None = None
) -> None:
    await world.execute(
        AspectReorderChildrenUseCase,
        AspectReorderChildrenArgs(
            ref_id=aspect.ref_id, new_order_of_child_aspects=list(order)
        ),
        as_user=as_user,
    )


async def test_the_children_take_the_order_given(world: World) -> None:
    """The archived ones left out."""
    health = await an_aspect(world, "Health")
    sleep = await an_aspect(world, "Sleep", parent=health)
    food = await an_aspect(world, "Food", parent=health)
    old = await an_aspect(world, "Old", parent=health)
    await world.execute(AspectArchiveUseCase, AspectArchiveArgs(ref_id=old.ref_id))

    await _reorder(world, health, food.ref_id, sleep.ref_id)

    assert (await load_aspect(world, health)).order_of_child_aspects == [
        food.ref_id,
        sleep.ref_id,
    ]


async def test_an_order_that_is_not_of_the_children_is_refused(world: World) -> None:
    """Missing one, with a stranger, or with one twice."""
    health = await an_aspect(world, "Health")
    work = await an_aspect(world, "Work")
    sleep = await an_aspect(world, "Sleep", parent=health)
    food = await an_aspect(world, "Food", parent=health)

    for wrong in (
        [sleep.ref_id],
        [sleep.ref_id, food.ref_id, work.ref_id],
        [sleep.ref_id, food.ref_id, sleep.ref_id],
    ):
        with pytest.raises(InputValidationError, match="does not match"):
            await _reorder(world, health, *wrong)

    assert (await load_aspect(world, health)).order_of_child_aspects == [
        sleep.ref_id,
        food.ref_id,
    ]


async def test_only_the_owner_reorders(world: World) -> None:
    """Another user is refused."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")
    sleep = await an_aspect(world, "Sleep", parent=health)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _reorder(world, health, sleep.ref_id, as_user=bob)
