"""Tests for making an aspect."""

import pytest
from jupiter.core.apps.life_plan.sub.aspects.name import AspectName
from jupiter.core.apps.life_plan.sub.aspects.root import MAX_ASPECT_DEPTH_FROM_ROOT
from jupiter.core.apps.life_plan.sub.aspects.use_case.create import (
    AspectCreateArgs,
    AspectCreateUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import (
    an_aspect,
    load_aspect,
    the_life_plan,
    the_root_aspect,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def test_an_aspect_goes_last_under_its_parent(world: World) -> None:
    """In the life plan of the workspace."""
    health = await an_aspect(world, "Health")
    work = await an_aspect(world, "Work")
    sleep = await an_aspect(world, "Sleep", parent=health)

    root = await the_root_aspect(world)
    assert str(sleep.name) == "Sleep"
    assert sleep.parent_aspect_ref_id == health.ref_id
    assert sleep.life_plan.ref_id == (await the_life_plan(world)).ref_id
    assert root.order_of_child_aspects[-2:] == [health.ref_id, work.ref_id]
    assert (await load_aspect(world, health)).order_of_child_aspects == [sleep.ref_id]


async def test_an_aspect_too_deep_is_refused(world: World) -> None:
    """Counted from the root."""
    parent = await the_root_aspect(world)
    for depth in range(1, MAX_ASPECT_DEPTH_FROM_ROOT):
        parent = await an_aspect(world, f"Level {depth}", parent=parent)

    with pytest.raises(InputValidationError, match="deeper"):
        await an_aspect(world, "Too deep", parent=parent)


async def test_an_aspect_under_someone_elses_is_refused(world: World) -> None:
    """Their life plan is theirs."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await an_aspect(world, "Sleep", parent=health, as_user=bob)


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    root = await the_root_aspect(world)
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(
            AspectCreateUseCase,
            AspectCreateArgs(parent_aspect_ref_id=root.ref_id, name=AspectName("X")),
        )
