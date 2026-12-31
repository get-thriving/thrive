"""Tests for finding the link to a user's picture."""

from jupiter.core.common.sub.images.sub.image.image_url import ImageUrl
from jupiter.core.common.sub.images.testing.builders import store_image, the_users_link
from jupiter.core.testing.world import World
from jupiter.core.users.root import User
from jupiter.core.users.service.load_user_avatar_url import LoadUserAvatarUrlService
from jupiter.core.users.testing.avatars import point_avatar_at
from jupiter.framework.base.entity_id import EntityId


async def _url(world: World) -> tuple[ImageUrl, User]:
    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(world.user_ref_id)
        url = await LoadUserAvatarUrlService(world.ports.image_store).do_it(uow, user)
    return url, user


async def test_with_no_picture_it_is_the_one_drawn_from_the_name(world: World) -> None:
    """A data URL, no trip to the store."""
    url, user = await _url(world)

    assert url == ImageUrl(user.generated_avatar.avatar_as_data_url)
    assert str(url).startswith("data:")


async def test_a_chosen_picture_is_served_from_the_store(world: World) -> None:
    """The store says where its picture is served from."""
    image = await store_image(world, the_users_link(world), path="mine.webp")
    await point_avatar_at(world, image.ref_id)

    url, _ = await _url(world)

    assert url == ImageUrl("/images/avatars/mine.webp")


async def test_a_dangling_pointer_falls_back_to_the_drawn_one(world: World) -> None:
    """A missing row is not worth failing a page for."""
    await point_avatar_at(world, EntityId("999"))

    url, user = await _url(world)

    assert url == ImageUrl(user.generated_avatar.avatar_as_data_url)
