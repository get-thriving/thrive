"""Tests for handing the grants of an aspect down to the aspects under it."""

from jupiter.core.apps.life_plan.sub.aspects.service.replicate_aspect_hierarchy_rights import (
    ReplicateAspectHierarchyRightsService,
)
from jupiter.core.apps.life_plan.sub.aspects.use_case.update import (
    AspectUpdateArgs,
    AspectUpdateUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import an_aspect, the_root_aspect
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    link_to,
    status_of,
    store_grant,
)
from jupiter.core.testing.world import World
from jupiter.framework.update_action import UpdateAction


async def test_a_new_aspect_inherits_the_grants_of_its_ancestors(
    world: World,
) -> None:
    """The nearest one wins for each user; the owner's own is not copied."""
    bob = await another_user(world, "Bob")
    carol = await another_user(world, "Carol", "carol@example.com")
    health = await an_aspect(world, "Health")
    await store_grant(world, link_to(health), bob, AccessLevel.READER)
    sleep = await an_aspect(world, "Sleep", parent=health)
    await store_grant(world, link_to(sleep), bob, AccessLevel.WRITER)
    await store_grant(world, link_to(health), carol, AccessLevel.READER)

    naps = await an_aspect(world, "Naps", parent=sleep)

    bobs = await status_of(world, link_to(naps), bob)
    carols = await status_of(world, link_to(naps), carol)
    assert bobs is not None
    assert bobs.access_level == AccessLevel.WRITER
    assert bobs.reason == AccessStatusReason.INHERITED
    assert carols is not None
    assert carols.access_level == AccessLevel.READER
    owners = await status_of(world, link_to(naps), world.user_ref_id)
    assert owners is not None
    assert owners.reason != AccessStatusReason.INHERITED


async def test_moving_an_aspect_hands_down_the_grants_of_its_new_place(
    world: World,
) -> None:
    """To it and to what is under it; what came from the old place goes."""
    bob = await another_user(world, "Bob")
    carol = await another_user(world, "Carol", "carol@example.com")
    health = await an_aspect(world, "Health")
    work = await an_aspect(world, "Work")
    await store_grant(world, link_to(health), bob, AccessLevel.READER)
    await store_grant(world, link_to(work), carol, AccessLevel.READER)
    sleep = await an_aspect(world, "Sleep", parent=health)
    naps = await an_aspect(world, "Naps", parent=sleep)

    await world.execute(
        AspectUpdateUseCase,
        AspectUpdateArgs(
            ref_id=sleep.ref_id,
            name=UpdateAction.do_nothing(),
            parent_aspect_ref_id=UpdateAction.change_to(work.ref_id),
        ),
    )

    for aspect in (sleep, naps):
        assert await status_of(world, link_to(aspect), bob) is None
        carols = await status_of(world, link_to(aspect), carol)
        assert carols is not None
        assert carols.reason == AccessStatusReason.INHERITED


async def test_the_root_inherits_nothing(world: World) -> None:
    """It has no ancestors."""
    the_root = await the_root_aspect(world)

    async with world.uow() as uow:
        await ReplicateAspectHierarchyRightsService().refresh_for_entity(
            world.domain_context(), uow, the_root
        )

    owners = await status_of(world, link_to(the_root), world.user_ref_id)
    assert owners is not None
    assert owners.reason != AccessStatusReason.INHERITED
