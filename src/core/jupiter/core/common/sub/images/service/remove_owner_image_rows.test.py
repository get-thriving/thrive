"""Tests for removing the rows of the images of an owner."""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.images.service.remove_owner_image_rows import (
    RemoveOwnerImageRowsService,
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


async def test_the_rows_of_an_owner_are_removed(world: World) -> None:
    """Archived ones too, and the objects are left to the caller."""
    mine = the_users_link(world)
    await store_image(world, mine, "a.webp")
    second = await store_image(world, mine, "b.webp")
    async with world.uow() as uow:
        await uow.get_for(Image).save(
            second.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    theirs = await store_image(world, EntityLink.std(User.__name__, bob), "c.webp")

    async with world.uow() as uow:
        await RemoveOwnerImageRowsService().do_it(world.domain_context(), uow, mine)

    async with world.uow() as uow:
        left = await uow.get_for(Image).find_all_generic(allow_archived=True)
    assert {image.ref_id for image in left} == {theirs.ref_id}
    assert await object_paths(world) == {"a.webp", "b.webp", "c.webp"}


async def test_an_owner_without_images_has_nothing_to_remove(world: World) -> None:
    """No error."""
    async with world.uow() as uow:
        await RemoveOwnerImageRowsService().do_it(
            world.domain_context(), uow, the_users_link(world)
        )
