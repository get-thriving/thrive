"""Tests for loading a stored image to serve it."""

import base64

import pytest
from jupiter.core.common.sub.images.image_store import ImageNotFoundError
from jupiter.core.common.sub.images.sub.image.image_content_type import ImageContentType
from jupiter.core.common.sub.images.sub.image.image_path import ImagePath
from jupiter.core.common.sub.images.sub.image.image_purpose import ImagePurpose
from jupiter.core.common.sub.images.sub.image.use_case.image_load import (
    ImageLoadArgs,
    ImageLoadUseCase,
)
from jupiter.core.common.sub.images.testing.builders import put_object
from jupiter.core.testing.world import AS_GUEST, World


async def test_anyone_with_the_path_loads_the_image(world: World) -> None:
    """Its bytes in base64, as JSON has no bytes."""
    path = await put_object(world, "a.webp", b"\x00\xffpicture")

    result = await world.execute(
        ImageLoadUseCase,
        ImageLoadArgs(purpose=ImagePurpose.AVATARS, path=path),
        as_user=AS_GUEST,
    )

    assert result.content_type is ImageContentType.WEBP
    assert base64.b64decode(result.content_base64) == b"\x00\xffpicture"


async def test_a_missing_image_is_not_found(world: World) -> None:
    """Which the WebAPI answers with a 404."""
    with pytest.raises(ImageNotFoundError):
        await world.execute(
            ImageLoadUseCase,
            ImageLoadArgs(purpose=ImagePurpose.AVATARS, path=ImagePath("nope.webp")),
            as_user=AS_GUEST,
        )
