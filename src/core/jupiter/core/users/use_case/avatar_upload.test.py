"""Tests for a user uploading their picture."""

import base64

import pytest
from jupiter.core.common.sub.images.sub.image.image_normaliser import MAX_INPUT_BYTES
from jupiter.core.common.sub.images.sub.image.image_url import ImageUrl
from jupiter.core.common.sub.images.sub.image.root import Image
from jupiter.core.common.sub.images.testing.builders import a_png, object_paths
from jupiter.core.testing.world import World
from jupiter.core.users.service.replace_user_avatar import ReplaceUserAvatarService
from jupiter.core.users.testing.avatars import avatar_pointer, image_or_none
from jupiter.core.users.use_case.avatar_upload import (
    UserAvatarUploadArgs,
    UserAvatarUploadUseCase,
)
from jupiter.framework.errors import InputValidationError

_RED = (200, 30, 30)
_BLUE = (30, 30, 200)


def _args(content: bytes) -> UserAvatarUploadArgs:
    return UserAvatarUploadArgs(image_base64=base64.b64encode(content).decode())


async def _the_avatar(world: World) -> Image:
    ref_id = await avatar_pointer(world)
    assert ref_id is not None
    image = await image_or_none(world, ref_id)
    assert image is not None
    return image


async def test_the_picture_is_stored_and_shown(world: World) -> None:
    """The store has it, the user points at it, and its link comes back."""
    result = await world.execute(UserAvatarUploadUseCase, _args(a_png(_RED)))

    image = await _the_avatar(world)
    assert await object_paths(world) == {image.store_path.the_path}
    assert result.avatar_url == ImageUrl(f"/images/avatars/{image.store_path}")


async def test_a_new_picture_takes_the_old_ones_place_in_the_store(
    world: World,
) -> None:
    """Only the latest object is left."""
    await world.execute(UserAvatarUploadUseCase, _args(a_png(_RED)))
    first = await _the_avatar(world)

    await world.execute(UserAvatarUploadUseCase, _args(a_png(_BLUE)))

    second = await _the_avatar(world)
    assert second.content_hash != first.content_hash
    assert await object_paths(world) == {second.store_path.the_path}


async def test_a_failed_save_leaves_no_object_behind(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The database did not take it, so the store forgets it too."""

    async def fails(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("the database is down")

    monkeypatch.setattr(ReplaceUserAvatarService, "do_it", fails)

    with pytest.raises(RuntimeError, match="the database is down"):
        await world.execute(UserAvatarUploadUseCase, _args(a_png()))

    assert await object_paths(world) == set()
    assert await avatar_pointer(world) is None


async def test_a_picture_too_big_is_refused_before_decoding(world: World) -> None:
    """Over the limit in base64 is over the limit."""
    too_long = "A" * (((MAX_INPUT_BYTES + 2) // 3) * 4 + 4)

    with pytest.raises(InputValidationError, match="too big"):
        await world.execute(
            UserAvatarUploadUseCase, UserAvatarUploadArgs(image_base64=too_long)
        )


@pytest.mark.parametrize("image_base64", ["not base64!", "abc"])
async def test_what_is_not_base64_is_refused(world: World, image_base64: str) -> None:
    """Bad characters and bad padding alike."""
    with pytest.raises(InputValidationError, match="could not be read"):
        await world.execute(
            UserAvatarUploadUseCase, UserAvatarUploadArgs(image_base64=image_base64)
        )


async def test_what_is_not_a_picture_is_refused_and_not_stored(world: World) -> None:
    """Bytes that are no image never reach the store."""
    with pytest.raises(InputValidationError):
        await world.execute(UserAvatarUploadUseCase, _args(b"just some text"))

    assert await object_paths(world) == set()
