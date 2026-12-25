"""Tests for removing the objects of the images of an owner."""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.images.impl.noop import NoOpImageStore
from jupiter.core.common.sub.images.service.remove_owner_image_objects import (
    RemoveOwnerImageObjectsService,
)
from jupiter.core.common.sub.images.sub.image.root import Image
from jupiter.core.common.sub.images.testing.builders import (
    object_paths,
    store_image,
    the_users_link,
)
from jupiter.core.testing.world import World
from jupiter.core.users.root import User
from jupiter.framework.base.entity_link import EntityLink


async def test_the_objects_of_an_owner_are_removed(world: World) -> None:
    """Archived ones too, and the rows are left alone."""
    mine = the_users_link(world)
    await store_image(world, mine, "a.webp")
    second = await store_image(world, mine, "b.webp")
    async with world.uow() as uow:
        await uow.get_for(Image).save(
            second.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    await store_image(world, EntityLink.std(User.__name__, bob), "c.webp")

    await RemoveOwnerImageObjectsService(
        world.ports.domain_storage_engine, world.ports.image_store
    ).do_it(mine)

    assert await object_paths(world) == {"c.webp"}
    async with world.uow() as uow:
        rows = await uow.get_for(Image).find_all_generic(allow_archived=True)
    assert len(rows) == 3


async def test_a_store_that_fails_fails_the_caller(world: World) -> None:
    """No one else would find the objects afterwards."""
    await store_image(world, the_users_link(world))

    with pytest.raises(Exception, match="no image store"):
        await RemoveOwnerImageObjectsService(
            world.ports.domain_storage_engine, NoOpImageStore()
        ).do_it(the_users_link(world))
