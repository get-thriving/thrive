"""Tests for handing the rights on a directory down to what is in it."""

from jupiter.core.apps.docs.service.replicate_dir_hierarchy_rights import (
    ReplicateDirHierarchyRightsService,
)
from jupiter.core.apps.docs.sub.dir.root import Dir
from jupiter.core.apps.docs.testing.builders import (
    a_tree,
    dir_link,
    doc_link,
    the_root_dir,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    drop_status,
    invite,
    status_of,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.update_action import UpdateAction


async def _access(
    world: World, link: EntityLink, user: EntityId
) -> tuple[AccessLevel, AccessStatusReason] | None:
    status = await status_of(world, link, user)
    return (status.access_level, status.reason) if status is not None else None


async def test_sharing_a_directory_shares_all_that_is_in_it(world: World) -> None:
    """Every directory and doc under it, however deep."""
    bob = await another_user(world)
    recipes, cakes, pancakes, sponge = await a_tree(world)

    await invite(world, dir_link(recipes), bob)

    inherited = (AccessLevel.READER, AccessStatusReason.INHERITED)
    assert await _access(world, dir_link(recipes), bob) == (
        AccessLevel.READER,
        AccessStatusReason.GRANT,
    )
    assert await _access(world, dir_link(cakes), bob) == inherited
    assert await _access(world, doc_link(pancakes), bob) == inherited
    assert await _access(world, doc_link(sponge), bob) == inherited
    assert await _access(world, dir_link(await the_root_dir(world)), bob) is None


async def test_the_strongest_right_wins(world: World) -> None:
    """From the nearest or a farther directory, or given on the doc itself."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    recipes, cakes, pancakes, sponge = await a_tree(world)

    await invite(world, dir_link(recipes), bob)
    await invite(world, dir_link(cakes), bob, level=AccessLevel.WRITER)
    await invite(world, doc_link(pancakes), carol, level=AccessLevel.WRITER)
    await invite(world, dir_link(recipes), carol)

    assert await _access(world, doc_link(sponge), bob) == (
        AccessLevel.WRITER,
        AccessStatusReason.INHERITED,
    )
    assert await _access(world, doc_link(pancakes), bob) == (
        AccessLevel.READER,
        AccessStatusReason.INHERITED,
    )
    assert await _access(world, doc_link(pancakes), carol) == (
        AccessLevel.WRITER,
        AccessStatusReason.GRANT,
    )
    assert await _access(world, doc_link(pancakes), world.user_ref_id) == (
        AccessLevel.OWNER,
        AccessStatusReason.GRANT,
    )


async def test_what_is_moved_out_keeps_only_its_own_rights(world: World) -> None:
    """Refreshing it and what is in it drops what it had from where it was."""
    bob = await another_user(world)
    recipes, cakes, _, sponge = await a_tree(world)
    await invite(world, dir_link(recipes), bob)
    await invite(world, doc_link(sponge), bob, level=AccessLevel.WRITER)
    root = await the_root_dir(world)

    async with world.uow() as uow:
        moved = cakes.update(
            world.domain_context(),
            name=UpdateAction.do_nothing(),
            parent_dir_ref_id=UpdateAction.change_to(root.ref_id),
        )
        moved = await uow.get_for(Dir).save(moved)
        await ReplicateDirHierarchyRightsService().refresh_for_dir_and_descendants(
            world.domain_context(), uow, moved
        )

    assert await _access(world, dir_link(cakes), bob) is None
    assert await _access(world, doc_link(sponge), bob) == (
        AccessLevel.WRITER,
        AccessStatusReason.GRANT,
    )
    assert await _access(world, dir_link(cakes), world.user_ref_id) == (
        AccessLevel.OWNER,
        AccessStatusReason.GRANT,
    )


async def test_a_new_doc_takes_the_rights_of_where_it_is_made(world: World) -> None:
    """Replicating them on it."""
    bob = await another_user(world)
    recipes, _, pancakes, _ = await a_tree(world)
    await invite(world, dir_link(recipes), bob)
    await drop_status(world, doc_link(pancakes), bob)
    assert await _access(world, doc_link(pancakes), bob) is None

    async with world.uow() as uow:
        await ReplicateDirHierarchyRightsService().replicate_for_entity(
            world.domain_context(), uow, pancakes
        )

    assert await _access(world, doc_link(pancakes), bob) == (
        AccessLevel.READER,
        AccessStatusReason.INHERITED,
    )


async def test_sharing_the_root_directory_shares_everything(world: World) -> None:
    """It has nothing above it to inherit from."""
    bob = await another_user(world)
    recipes, _, _, sponge = await a_tree(world)

    await invite(world, dir_link(await the_root_dir(world)), bob)

    inherited = (AccessLevel.READER, AccessStatusReason.INHERITED)
    assert await _access(world, dir_link(await the_root_dir(world)), bob) == (
        AccessLevel.READER,
        AccessStatusReason.GRANT,
    )
    assert await _access(world, dir_link(recipes), bob) == inherited
    assert await _access(world, doc_link(sponge), bob) == inherited
