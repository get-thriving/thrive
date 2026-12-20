"""Builders for images, in a `World`."""

import io

from jupiter.core.common.sub.images.root import ImageDomainRepository
from jupiter.core.common.sub.images.sub.image.image_content_hash import ImageContentHash
from jupiter.core.common.sub.images.sub.image.image_content_type import ImageContentType
from jupiter.core.common.sub.images.sub.image.image_path import ImagePath
from jupiter.core.common.sub.images.sub.image.image_purpose import ImagePurpose
from jupiter.core.common.sub.images.sub.image.image_source import ImageSource
from jupiter.core.common.sub.images.sub.image.root import Image
from jupiter.core.common.sub.images.sub.image.stored_image import StoredImage
from jupiter.core.testing.world import World
from jupiter.core.users.root import User
from jupiter.framework.base.entity_link import EntityLink
from PIL import Image as PilImage


def a_stored_image(content: bytes = b"not really a webp") -> StoredImage:
    """Some bytes, as the store holds them."""
    return StoredImage(content, ImageContentType.WEBP)


def a_png(colour: tuple[int, int, int] = (30, 30, 200), size: int = 256) -> bytes:
    """A real picture, one colour, big enough to be taken as an avatar."""
    output = io.BytesIO()
    PilImage.new("RGB", (size, size), colour).save(output, format="PNG")
    return output.getvalue()


def the_users_link(world: World) -> EntityLink:
    """The world's user, as the owner of an image."""
    return EntityLink.std(User.__name__, world.user_ref_id)


async def put_object(world: World, path: str, content: bytes = b"bytes") -> ImagePath:
    """Put an object in the world's store, with no row naming it."""
    image_path = ImagePath(path)
    await world.ports.image_store.put(
        ImagePurpose.AVATARS, image_path, a_stored_image(content)
    )
    return image_path


async def store_image(
    world: World,
    owner: EntityLink,
    path: str = "abc.webp",
    content: bytes = b"not really a webp",
) -> Image:
    """An image in the world's store, and the row that names it."""
    image_path = await put_object(world, path, content)
    async with world.uow() as uow:
        domain = await uow.get(ImageDomainRepository).load_the_image_domain()
        return await uow.get_for(Image).create(
            Image.new_image(
                world.domain_context(),
                image_domain_ref_id=domain.ref_id,
                owner=owner,
                purpose=ImagePurpose.AVATARS,
                store_path=image_path,
                content_hash=ImageContentHash.from_content(content),
                size_in_bytes=len(content),
                width=10,
                height=10,
                source=ImageSource.UPLOADED,
            )
        )


async def object_paths(world: World) -> set[str]:
    """The paths of the objects in the world's store."""
    return {
        info.path.the_path
        async for info in world.ports.image_store.list_images(ImagePurpose.AVATARS)
    }
