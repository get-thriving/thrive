"""Tests for removing the image a user shows, from the database only."""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.images.sub.image.root import Image
from jupiter.core.common.sub.images.testing.builders import (
    object_paths,
    store_image,
    the_users_link,
)
from jupiter.core.testing.world import World
from jupiter.core.users.root import User
from jupiter.core.users.service.remove_user_avatar_image import (
    RemoveUserAvatarImageService,
)
from jupiter.core.users.testing.avatars import (
    avatar_pointer,
    image_or_none,
    point_avatar_at,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


async def _remove(world: World) -> Image | None:
    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(world.user_ref_id)
        return await RemoveUserAvatarImageService().do_it(
            world.domain_context(), uow, user
        )


async def test_nothing_to_remove_without_a_picture(world: World) -> None:
    """The picture drawn from the name has no row."""
    assert await _remove(world) is None


async def test_removes_the_row_but_leaves_the_pointer_and_the_object(
    world: World,
) -> None:
    """Only the row goes: the store is the caller's, after the commit."""
    image = await store_image(world, the_users_link(world))
    await point_avatar_at(world, image.ref_id)

    removed = await _remove(world)

    assert removed is not None
    assert removed.ref_id == image.ref_id
    assert await image_or_none(world, image.ref_id) is None
    assert await avatar_pointer(world) == image.ref_id
    assert await object_paths(world) == {"abc.webp"}


async def test_removes_an_archived_picture_too(world: World) -> None:
    """Archived or not, it is still the user's."""
    image = await store_image(world, the_users_link(world))
    async with world.uow() as uow:
        await uow.get_for(Image).save(
            image.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )
    await point_avatar_at(world, image.ref_id)

    removed = await _remove(world)

    assert removed is not None
    assert await image_or_none(world, image.ref_id) is None


async def test_a_dangling_pointer_removes_nothing(world: World) -> None:
    """Pointing at a row that is gone is no error."""
    await point_avatar_at(world, EntityId("999"))

    assert await _remove(world) is None


async def test_never_removes_someone_elses_picture(world: World) -> None:
    """Whatever the pointer says, another user's image stays."""
    grace_ref_id, _ = await world.sign_up(EmailAddress("grace@example.com"))
    graces = await store_image(world, EntityLink.std(User.__name__, grace_ref_id))
    await point_avatar_at(world, graces.ref_id)

    assert await _remove(world) is None
    assert await image_or_none(world, graces.ref_id) is not None
