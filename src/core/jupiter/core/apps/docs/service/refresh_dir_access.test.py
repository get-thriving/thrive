"""Tests for working out again the access to a directory and what is in it."""

from jupiter.core.apps.docs.service.refresh_dir_access import RefreshDirAccessService
from jupiter.core.apps.docs.testing.builders import a_tree, dir_link, doc_link
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    drop_status,
    invite,
    status_of,
)
from jupiter.core.testing.world import World


async def test_the_directory_and_all_in_it_get_their_access_again(
    world: World,
) -> None:
    """From the grants there are."""
    bob = await another_user(world)
    recipes, cakes, pancakes, sponge = await a_tree(world)
    await invite(world, dir_link(recipes), bob)
    for link in (dir_link(cakes), doc_link(pancakes), doc_link(sponge)):
        await drop_status(world, link, bob)

    async with world.uow() as uow:
        await RefreshDirAccessService().refresh_for_entity(
            world.domain_context(), uow, recipes.ref_id
        )

    for link in (dir_link(cakes), doc_link(pancakes), doc_link(sponge)):
        status = await status_of(world, link, bob)
        assert status is not None
        assert status.access_level == AccessLevel.READER
