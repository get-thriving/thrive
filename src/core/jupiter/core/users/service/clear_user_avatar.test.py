"""Tests for going back to the picture drawn from a user's name."""

from jupiter.core.common.sub.images.sub.image.root import Image
from jupiter.core.common.sub.images.testing.builders import (
    object_paths,
    store_image,
    the_users_link,
)
from jupiter.core.testing.world import World
from jupiter.core.users.service.clear_user_avatar import ClearUserAvatarService
from jupiter.core.users.testing.avatars import (
    avatar_pointer,
    image_or_none,
    point_avatar_at,
)


async def _clear(world: World) -> Image | None:
    async with world.uow() as uow:
        return await ClearUserAvatarService().do_it(
            world.domain_context(), uow, world.user_ref_id
        )


async def test_clears_the_pointer_and_the_row(world: World) -> None:
    """The user shows the drawn picture, and the old one's object is left to the caller."""
    image = await store_image(world, the_users_link(world))
    await point_avatar_at(world, image.ref_id)

    removed = await _clear(world)

    assert removed is not None
    assert removed.store_path == image.store_path
    assert await avatar_pointer(world) is None
    assert await image_or_none(world, image.ref_id) is None
    assert await object_paths(world) == {"abc.webp"}


async def test_clearing_with_no_picture_is_harmless(world: World) -> None:
    """Nothing removed, nothing pointed at."""
    assert await _clear(world) is None
    assert await avatar_pointer(world) is None
