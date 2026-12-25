"""Tests for changing an aspect."""

import pytest
from jupiter.core.apps.life_plan.sub.aspects.name import AspectName
from jupiter.core.apps.life_plan.sub.aspects.root import (
    MAX_ASPECT_DEPTH_FROM_ROOT,
    Aspect,
)
from jupiter.core.apps.life_plan.sub.aspects.use_case.update import (
    AspectUpdateArgs,
    AspectUpdateResult,
    AspectUpdateUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import (
    an_aspect,
    load_aspect,
    the_root_aspect,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError


async def _update(
    world: World,
    aspect: Aspect,
    *,
    name: str | None = None,
    parent: EntityId | None | str = "keep",
    as_user: EntityId | None = None,
) -> AspectUpdateResult:
    return await world.execute(
        AspectUpdateUseCase,
        AspectUpdateArgs(
            ref_id=aspect.ref_id,
            name=(
                UpdateAction.change_to(AspectName(name))
                if name is not None
                else UpdateAction.do_nothing()
            ),
            parent_aspect_ref_id=(
                UpdateAction.do_nothing()
                if isinstance(parent, str)
                else UpdateAction.change_to(parent)
            ),
        ),
        as_user=as_user,
    )


async def test_an_aspect_is_renamed(world: World) -> None:
    """And stays where it is."""
    health = await an_aspect(world, "Health")

    result = await _update(world, health, name="Body")

    assert str(result.updated_aspect.name) == "Body"
    assert result.updated_aspect.parent_aspect_ref_id == health.parent_aspect_ref_id


async def test_an_aspect_moves_from_one_parent_to_another(world: World) -> None:
    """Out of the order of the old one, last in that of the new one."""
    health = await an_aspect(world, "Health")
    work = await an_aspect(world, "Work")
    sleep = await an_aspect(world, "Sleep", parent=health)
    rest = await an_aspect(world, "Rest", parent=work)

    await _update(world, sleep, parent=work.ref_id)

    assert (await load_aspect(world, sleep)).parent_aspect_ref_id == work.ref_id
    assert (await load_aspect(world, health)).order_of_child_aspects == []
    assert (await load_aspect(world, work)).order_of_child_aspects == [
        rest.ref_id,
        sleep.ref_id,
    ]


async def test_moves_that_break_the_tree_are_refused(world: World) -> None:
    """Under its own child, too deep, the root under anything, or off the tree."""
    root = await the_root_aspect(world)
    health = await an_aspect(world, "Health")
    sleep = await an_aspect(world, "Sleep", parent=health)
    deep = root
    for depth in range(1, MAX_ASPECT_DEPTH_FROM_ROOT):
        deep = await an_aspect(world, f"Level {depth}", parent=deep)

    with pytest.raises(InputValidationError, match="cycles"):
        await _update(world, health, parent=sleep.ref_id)
    with pytest.raises(InputValidationError, match="deeper"):
        await _update(world, sleep, parent=deep.ref_id)
    with pytest.raises(InputValidationError, match="root"):
        await _update(world, root, parent=health.ref_id)
    with pytest.raises(InputValidationError, match="root"):
        await _update(world, root, parent=None)
    with pytest.raises(InputValidationError, match="must have a parent"):
        await _update(world, health, parent=None)

    assert (await load_aspect(world, health)).parent_aspect_ref_id == root.ref_id
    assert (await load_aspect(world, sleep)).parent_aspect_ref_id == health.ref_id


async def test_what_is_under_an_aspect_moves_with_it(world: World) -> None:
    """So it must fit under the new parent too."""
    root = await the_root_aspect(world)
    health = await an_aspect(world, "Health")
    sleep = await an_aspect(world, "Sleep", parent=health)
    levels = []
    deep = root
    for depth in range(1, MAX_ASPECT_DEPTH_FROM_ROOT - 1):
        deep = await an_aspect(world, f"Level {depth}", parent=deep)
        levels.append(deep)

    with pytest.raises(InputValidationError, match="deeper"):
        await _update(world, health, parent=levels[-1].ref_id)
    await _update(world, health, parent=levels[-2].ref_id)

    assert (await load_aspect(world, health)).parent_aspect_ref_id == levels[-2].ref_id
    assert (await load_aspect(world, sleep)).parent_aspect_ref_id == health.ref_id


async def test_only_the_owner_changes_an_aspect(world: World) -> None:
    """Another user is refused."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, health, name="Body", as_user=bob)


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    health = await an_aspect(world, "Health")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _update(world, health, name="Body")


async def test_keeping_the_parent_of_an_aspect_is_no_move(world: World) -> None:
    """The orders stay as they are."""
    work = await an_aspect(world, "Work")
    health = await an_aspect(world, "Health")
    root = await the_root_aspect(world)

    await _update(world, health, parent=root.ref_id)

    assert (await the_root_aspect(world)).order_of_child_aspects == [
        work.ref_id,
        health.ref_id,
    ]
    assert (await load_aspect(world, health)).parent_aspect_ref_id == root.ref_id
