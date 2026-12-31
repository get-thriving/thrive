"""Tests for archiving an aspect."""

import pytest
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.life_plan.sub.aspects.use_case.archive import (
    AspectArchiveArgs,
    AspectArchiveUseCase,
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
from jupiter.framework.use_case import UnavailableForContextError


async def _archive(
    world: World, aspect: Aspect, *, as_user: EntityId | None = None
) -> None:
    await world.execute(
        AspectArchiveUseCase, AspectArchiveArgs(ref_id=aspect.ref_id), as_user=as_user
    )


async def test_an_aspect_hands_its_children_and_links_to_its_parent(
    world: World,
) -> None:
    """Then it is archived with what hangs off it."""
    health = await an_aspect(world, "Health")
    sleep = await an_aspect(world, "Sleep", parent=health)
    naps = await an_aspect(world, "Naps", parent=sleep)
    goal = await a_goal(world, sleep, "Sleep eight hours")
    todo = (
        await a_todo(world, "Buy a pillow", aspect_ref_id=sleep.ref_id)
    ).new_todo_task
    big_plan = await a_big_plan(world, "New bed", aspect_ref_id=sleep.ref_id)
    await dress_up(world, link_to(sleep), contact=False, location=False)

    await _archive(world, sleep)

    assert (await load_aspect(world, sleep)).archived
    assert (await load_aspect(world, naps)).parent_aspect_ref_id == health.ref_id
    assert (await load_aspect(world, health)).order_of_child_aspects == [naps.ref_id]
    async with world.uow() as uow:
        assert (await uow.get_for(Goal).load_by_id(goal.ref_id)).aspect_ref_id == (
            health.ref_id
        )
        assert (
            await uow.get_for(TodoTask).load_by_id(todo.ref_id)
        ).aspect_ref_id == health.ref_id
        assert (
            await uow.get_for(BigPlan).load_by_id(big_plan.ref_id)
        ).aspect_ref_id == health.ref_id
    hanging = await what_hangs_off(world, link_to(sleep))
    assert hanging["notes"] == [True]
    assert hanging["tag_links"] == [True]


async def test_the_root_cannot_be_archived(world: World) -> None:
    """It holds the whole tree."""
    with pytest.raises(InputValidationError):
        await _archive(world, await the_root_aspect(world))


async def test_only_the_owner_archives_an_aspect(world: World) -> None:
    """Another user is refused."""
    bob = await another_user(world, "Bob")
    health = await an_aspect(world, "Health")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _archive(world, health, as_user=bob)

    assert not (await load_aspect(world, health)).archived


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    health = await an_aspect(world, "Health")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _archive(world, health)
