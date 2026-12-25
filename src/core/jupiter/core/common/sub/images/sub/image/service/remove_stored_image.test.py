"""Tests for removing the object of an image the database let go of."""

import logging

import pytest
from jupiter.core.common.sub.images.impl.noop import NoOpImageStore
from jupiter.core.common.sub.images.sub.image.image_path import ImagePath
from jupiter.core.common.sub.images.sub.image.image_purpose import ImagePurpose
from jupiter.core.common.sub.images.sub.image.service.remove_stored_image import (
    RemoveStoredImageService,
)
from jupiter.core.common.sub.images.testing.builders import object_paths, put_object
from jupiter.core.testing.world import World


async def test_the_object_is_removed_from_the_store(world: World) -> None:
    """And one that is not there is no error."""
    path = await put_object(world, "a.webp")
    service = RemoveStoredImageService(world.ports.image_store)

    await service.do_it(ImagePurpose.AVATARS, path)
    await service.do_it(ImagePurpose.AVATARS, path)

    assert await object_paths(world) == set()


async def test_a_store_that_fails_is_logged_not_raised(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The row is gone already; the cleanup job finds what is left."""
    service = RemoveStoredImageService(NoOpImageStore())

    with caplog.at_level(logging.ERROR):
        await service.do_it(ImagePurpose.AVATARS, ImagePath("a.webp"))

    assert "it is left behind" in caplog.text
