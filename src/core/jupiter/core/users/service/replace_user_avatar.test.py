"""Tests for showing a new picture in place of a user's old one."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.images.root import ImageDomainRepository
from jupiter.core.common.sub.images.sub.image.image_normaliser import (
    ImageNormaliser,
    NormalisedImage,
)
from jupiter.core.common.sub.images.sub.image.image_path import ImagePath
from jupiter.core.common.sub.images.sub.image.image_purpose import ImagePurpose
from jupiter.core.common.sub.images.sub.image.image_source import ImageSource
from jupiter.core.common.sub.images.sub.image.root import Image
from jupiter.core.common.sub.images.testing.builders import (
    a_png,
    store_image,
    the_users_link,
)
from jupiter.core.testing.world import World
from jupiter.core.users.root import User
from jupiter.core.users.service.replace_user_avatar import ReplaceUserAvatarService
from jupiter.core.users.testing.avatars import (
    avatar_pointer,
    image_or_none,
    point_avatar_at,
)
from jupiter.framework.base.entity_link import EntityLink


def _picture() -> NormalisedImage:
    return ImageNormaliser().normalise(a_png())


async def _replace(world: World, path: str) -> tuple[Image, Image | None]:
    async with world.uow() as uow:
        return await ReplaceUserAvatarService().do_it(
            world.domain_context(),
            uow,
            world.user_ref_id,
            ImagePath(path),
            _picture(),
            ImageSource.UPLOADED,
        )


async def test_the_first_picture_is_made_and_pointed_at(world: World) -> None:
    """A row for the picture, owned by the user, and the user shows it."""
    picture = _picture()

    image, replaced = await _replace(world, "new.webp")

    assert replaced is None
    assert await avatar_pointer(world) == image.ref_id
    assert image.owner == the_users_link(world)
    assert image.purpose == ImagePurpose.AVATARS
    assert image.store_path == ImagePath("new.webp")
    assert image.source == ImageSource.UPLOADED
    assert (image.content_hash, image.size_in_bytes, image.width, image.height) == (
        picture.content_hash,
        picture.size_in_bytes,
        picture.width,
        picture.height,
    )


async def test_a_second_picture_replaces_the_first(world: World) -> None:
    """The old row goes and is handed back, for its object to go after the commit."""
    first, _ = await _replace(world, "first.webp")

    second, replaced = await _replace(world, "second.webp")

    assert replaced is not None
    assert replaced.store_path == ImagePath("first.webp")
    assert await avatar_pointer(world) == second.ref_id
    async with world.uow() as uow:
        domain = await uow.get(ImageDomainRepository).load_the_image_domain()
        stored = await uow.get_for(Image).find_all(domain.ref_id, allow_archived=True)
    assert [i.store_path for i in stored] == [ImagePath("second.webp")]
    assert replaced.ref_id == first.ref_id


async def test_someone_elses_picture_is_not_replaced(world: World) -> None:
    """A pointer at another user's image moves, but their image stays."""
    grace_ref_id, _ = await world.sign_up(EmailAddress("grace@example.com"))
    graces = await store_image(world, EntityLink.std(User.__name__, grace_ref_id))
    await point_avatar_at(world, graces.ref_id)

    image, replaced = await _replace(world, "mine.webp")

    assert replaced is None
    assert await avatar_pointer(world) == image.ref_id
    assert await image_or_none(world, graces.ref_id) is not None
