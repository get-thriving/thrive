"""Tests for a user going back to the picture drawn from their name."""

import base64

from jupiter.core.common.sub.images.sub.image.image_url import ImageUrl
from jupiter.core.common.sub.images.testing.builders import a_png, object_paths
from jupiter.core.testing.world import World
from jupiter.core.users.testing.avatars import avatar_pointer
from jupiter.core.users.use_case.avatar_clear import (
    UserAvatarClearArgs,
    UserAvatarClearUseCase,
)
from jupiter.core.users.use_case.avatar_upload import (
    UserAvatarUploadArgs,
    UserAvatarUploadUseCase,
)


async def test_clears_the_picture_and_its_object(world: World) -> None:
    """The user shows the drawn picture and the store is emptied."""
    await world.execute(
        UserAvatarUploadUseCase,
        UserAvatarUploadArgs(image_base64=base64.b64encode(a_png()).decode()),
    )

    result = await world.execute(UserAvatarClearUseCase, UserAvatarClearArgs())

    user = await world.user()
    assert result.avatar_url == ImageUrl(user.generated_avatar.avatar_as_data_url)
    assert await avatar_pointer(world) is None
    assert await object_paths(world) == set()


async def test_clearing_with_no_picture_gives_the_drawn_one(world: World) -> None:
    """Nothing to remove is no error."""
    result = await world.execute(UserAvatarClearUseCase, UserAvatarClearArgs())

    assert str(result.avatar_url).startswith("data:")
