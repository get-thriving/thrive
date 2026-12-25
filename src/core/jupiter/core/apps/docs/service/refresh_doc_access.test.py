"""Tests for working out again the access to a doc."""

from jupiter.core.apps.docs.service.refresh_doc_access import RefreshDocAccessService
from jupiter.core.apps.docs.testing.builders import a_tree, dir_link, doc_link
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    drop_status,
    invite,
    status_of,
)
from jupiter.core.testing.world import World


async def test_a_doc_gets_its_access_again_from_its_directories(
    world: World,
) -> None:
    """And from its own grants."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    recipes, _, _, sponge = await a_tree(world)
    await invite(world, dir_link(recipes), bob)
    await invite(world, doc_link(sponge), carol, level=AccessLevel.WRITER)
    await drop_status(world, doc_link(sponge), bob)
    await drop_status(world, doc_link(sponge), carol)

    async with world.uow() as uow:
        await RefreshDocAccessService().refresh_for_entity(
            world.domain_context(), uow, sponge.ref_id
        )

    bobs = await status_of(world, doc_link(sponge), bob)
    carols = await status_of(world, doc_link(sponge), carol)
    assert bobs is not None
    assert (bobs.access_level, bobs.reason) == (
        AccessLevel.READER,
        AccessStatusReason.INHERITED,
    )
    assert carols is not None
    assert (carols.access_level, carols.reason) == (
        AccessLevel.WRITER,
        AccessStatusReason.GRANT,
    )
