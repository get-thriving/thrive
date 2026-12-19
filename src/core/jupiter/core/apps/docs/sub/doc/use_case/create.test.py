"""Tests for making a doc in a directory."""

from jupiter.core.apps.docs.testing.builders import a_dir, a_doc, the_root_dir
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    link_to,
    status_of,
)
from jupiter.core.testing.world import World


async def test_a_doc_is_made_in_a_directory(world: World) -> None:
    """And its maker owns it."""
    root = await the_root_dir(world)

    doc = await a_doc(world, root.ref_id)

    assert doc.parent_dir_ref_id == root.ref_id
    status = await status_of(world, link_to(doc), world.user_ref_id)
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_what_a_writer_makes_in_a_shared_directory_is_the_owners(
    world: World,
) -> None:
    """The writer can still change it."""
    bob = await another_user(world)
    recipes = await a_dir(world, (await the_root_dir(world)).ref_id)
    await invite(world, link_to(recipes), bob, level=AccessLevel.WRITER)

    doc = await a_doc(world, recipes.ref_id, as_user=bob)

    anns = await status_of(world, link_to(doc), world.user_ref_id)
    bobs = await status_of(world, link_to(doc), bob)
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
