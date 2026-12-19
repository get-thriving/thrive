"""Tests for making a directory in another."""

from jupiter.core.apps.docs.root import DocCollection
from jupiter.core.apps.docs.testing.builders import a_dir, the_root_dir
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    link_to,
    status_of,
)
from jupiter.core.testing.world import World


async def test_a_directory_is_made_in_another(world: World) -> None:
    """And its maker owns it."""
    root = await the_root_dir(world)

    recipes = await a_dir(world, root.ref_id)

    assert recipes.parent_dir_ref_id == root.ref_id
    assert recipes.doc_collection.ref_id == root.doc_collection.ref_id
    status = await status_of(world, link_to(recipes), world.user_ref_id)
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_what_a_writer_makes_in_a_shared_directory_is_the_owners(
    world: World,
) -> None:
    """It is filed with the owner's docs, and the writer can still change it."""
    bob = await another_user(world)
    recipes = await a_dir(world, (await the_root_dir(world)).ref_id)
    await invite(world, link_to(recipes), bob, level=AccessLevel.WRITER)

    cakes = await a_dir(world, recipes.ref_id, "Cakes", as_user=bob)

    async with world.uow() as uow:
        collection = await uow.get_for(DocCollection).load_by_parent(
            world.workspace_ref_id
        )
    assert cakes.doc_collection.ref_id == collection.ref_id
    anns = await status_of(world, link_to(cakes), world.user_ref_id)
    bobs = await status_of(world, link_to(cakes), bob)
    assert anns is not None
    assert (anns.access_level, anns.reason) == (
        AccessLevel.OWNER,
        AccessStatusReason.GRANT,
    )
    assert bobs is not None
    assert (bobs.access_level, bobs.reason) == (
        AccessLevel.WRITER,
        AccessStatusReason.INHERITED,
    )
