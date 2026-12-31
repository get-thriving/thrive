"""Tests for removing an aspect."""

import pytest
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.life_plan.sub.aspects.use_case.remove import (
    AspectRemoveArgs,
    AspectRemoveUseCase,
)
from jupiter.core.apps.life_plan.sub.goals.root import Goal
from jupiter.core.apps.life_plan.testing.builders import (
    a_goal,
    an_aspect,
    load_aspect,
    the_root_aspect,
)
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, link_to
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


async def _remove(
    world: World,
    aspect: Aspect,
    backup: Aspect | None = None,
    *,
    as_user: EntityId | None = None,
) -> None:
    await world.execute(
        AspectRemoveUseCase,
        AspectRemoveArgs(
            ref_id=aspect.ref_id,
            backup_aspect_ref_id=backup.ref_id if backup is not None else None,
        ),
        as_user=as_user,
    )


async def test_the_links_go_to_the_backup_and_the_children_to_the_parent(
    world: World,
) -> None:
    """Goals included, so none is removed with it; what hangs off it goes."""
    health = await an_aspect(world, "Health")
    work = await an_aspect(world, "Work")
    sleep = await an_aspect(world, "Sleep", parent=health)
    naps = await an_aspect(world, "Naps", parent=sleep)
    goal = await a_goal(world, sleep, "Sleep eight hours")
    todo = (
        await a_todo(world, "Buy a pillow", aspect_ref_id=sleep.ref_id)
    ).new_todo_task
    big_plan = await a_big_plan(world, "New bed", aspect_ref_id=sleep.ref_id)
    await dress_up(world, link_to(sleep), contact=False, location=False)

    await _remove(world, sleep, work)

    with pytest.raises(EntityNotFoundError):
        await load_aspect(world, sleep)
    assert (await load_aspect(world, naps)).parent_aspect_ref_id == health.ref_id
    assert (await load_aspect(world, health)).order_of_child_aspects == [naps.ref_id]
    async with world.uow() as uow:
        for kind, ref_id in (
            (Goal, goal.ref_id),
            (TodoTask, todo.ref_id),
            (BigPlan, big_plan.ref_id),
        ):
            stored = await uow.get_for(kind).load_by_id(ref_id)
            assert vars(stored)["aspect_ref_id"] == work.ref_id
    hanging = await what_hangs_off(world, link_to(sleep))
    assert hanging["notes"] == []
    assert hanging["tag_links"] == []


async def test_without_a_backup_the_links_go_to_the_parent(world: World) -> None:
    """The parent is the backup."""
    health = await an_aspect(world, "Health")
    sleep = await an_aspect(world, "Sleep", parent=health)
    goal = await a_goal(world, sleep, "Sleep eight hours")

    await _remove(world, sleep)

    async with world.uow() as uow:
        assert (await uow.get_for(Goal).load_by_id(goal.ref_id)).aspect_ref_id == (
            health.ref_id
        )


async def test_backups_that_cannot_be_are_refused(world: World) -> None:
    """The aspect itself, or one of another life plan."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")
    bobs = await an_aspect(world, "Bob's", as_user=bob)

    with pytest.raises(InputValidationError, match="own backup"):
        await _remove(world, health, health)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _remove(world, health, bobs)
    with pytest.raises(InputValidationError):
        await _remove(world, await the_root_aspect(world))

    assert not (await load_aspect(world, health)).archived


async def test_only_the_owner_removes_an_aspect(world: World) -> None:
    """Another user is refused."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _remove(world, health, as_user=bob)


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    health = await an_aspect(world, "Health")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _remove(world, health)
