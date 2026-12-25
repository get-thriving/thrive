"""Tests for showing the picture Google has for a user."""

import io
from collections.abc import Awaitable, Callable

import pytest
from jupiter.core.auth.service.apply_google_profile_picture import (
    ApplyGoogleProfilePictureService,
)
from jupiter.core.auth.sub.google.profile_picture_fetcher import (
    GoogleProfilePictureFetcher,
)
from jupiter.core.common.sub.images.sub.image.image_source import ImageSource
from jupiter.core.common.sub.images.sub.image.root import Image
from jupiter.core.common.sub.images.testing.builders import (
    object_paths,
    store_image,
    the_users_link,
)
from jupiter.core.testing.world import World
from jupiter.core.users.root import User
from jupiter.core.users.service.replace_user_avatar import ReplaceUserAvatarService
from PIL import Image as PilImage

_URL = "https://lh3.googleusercontent.com/a/picture=s96-c"
_RED = (200, 30, 30)
_BLUE = (30, 30, 200)


def _png(colour: tuple[int, int, int]) -> bytes:
    output = io.BytesIO()
    PilImage.new("RGB", (256, 256), colour).save(output, format="PNG")
    return output.getvalue()


class _Fetcher(GoogleProfilePictureFetcher):
    """Hands out the bytes it was given, and can act while it "downloads"."""

    def __init__(
        self,
        content: bytes | None,
        during: Callable[[], Awaitable[None]] | None = None,
        error: Exception | None = None,
    ) -> None:
        super().__init__()
        self._content = content
        self._during = during
        self._error = error
        self.urls: list[str] = []

    async def fetch(self, picture_url: str) -> bytes | None:
        self.urls.append(picture_url)
        if self._during is not None:
            await self._during()
        if self._error is not None:
            raise self._error
        return self._content


async def _apply(
    world: World,
    fetcher: _Fetcher,
    *,
    fill_empty: bool,
    picture_url: str | None = _URL,
) -> None:
    await ApplyGoogleProfilePictureService(
        world.ports.domain_storage_engine, world.ports.image_store, fetcher
    ).do_it(
        world.domain_context(), world.user_ref_id, picture_url, fill_empty=fill_empty
    )


async def _avatar(world: World) -> Image | None:
    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(world.user_ref_id)
        if user.avatar_image_ref_id is None:
            return None
        return await uow.get_for(Image).load_by_id(user.avatar_image_ref_id)


async def _uploaded_avatar(world: World) -> Image:
    image = await store_image(world, the_users_link(world))
    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(world.user_ref_id)
        await uow.get_for(User).save(
            user.change_avatar(world.domain_context(), image.ref_id)
        )
    return image


async def test_no_picture_changes_nothing(world: World) -> None:
    """Not every Google account has one."""
    fetcher = _Fetcher(_png(_RED))

    await _apply(world, fetcher, fill_empty=True, picture_url=None)

    assert fetcher.urls == []
    assert await _avatar(world) is None


async def test_an_empty_spot_is_filled_when_asked(world: World) -> None:
    """On signing up and on linking, the user gets Google's picture."""
    await _apply(world, _Fetcher(_png(_RED)), fill_empty=True)

    avatar = await _avatar(world)
    assert avatar is not None
    assert avatar.source == ImageSource.GOOGLE
    assert await object_paths(world) == {avatar.store_path.the_path}


async def test_an_empty_spot_stays_empty_otherwise(world: World) -> None:
    """Someone who removed their picture does not get it back the next day."""
    fetcher = _Fetcher(_png(_RED))

    await _apply(world, fetcher, fill_empty=False)

    assert fetcher.urls == []
    assert await _avatar(world) is None


async def test_an_uploaded_picture_is_never_replaced(world: World) -> None:
    """Not even when asked to fill an empty spot."""
    uploaded = await _uploaded_avatar(world)
    fetcher = _Fetcher(_png(_RED))

    await _apply(world, fetcher, fill_empty=True)

    assert fetcher.urls == []
    assert await _avatar(world) == uploaded


async def test_a_google_picture_follows_google(world: World) -> None:
    """A new one replaces it, and the old one leaves the store."""
    await _apply(world, _Fetcher(_png(_RED)), fill_empty=True)
    first = await _avatar(world)

    await _apply(world, _Fetcher(_png(_BLUE)), fill_empty=False)

    second = await _avatar(world)
    assert first is not None
    assert second is not None
    assert second.store_path != first.store_path
    assert second.content_hash != first.content_hash
    assert second.source == ImageSource.GOOGLE
    assert await object_paths(world) == {second.store_path.the_path}


async def test_the_same_google_picture_is_left_alone(world: World) -> None:
    """Nothing is stored again when Google's picture has not changed."""
    await _apply(world, _Fetcher(_png(_RED)), fill_empty=True)
    first = await _avatar(world)

    await _apply(world, _Fetcher(_png(_RED)), fill_empty=False)

    assert await _avatar(world) == first
    assert first is not None
    assert await object_paths(world) == {first.store_path.the_path}


async def test_a_picture_that_would_not_download_changes_nothing(
    world: World,
) -> None:
    """The fetcher has said why in the log."""
    await _apply(world, _Fetcher(None), fill_empty=True)

    assert await _avatar(world) is None
    assert await object_paths(world) == set()


async def test_whatever_goes_wrong_leaves_the_user_as_they_were(
    world: World,
) -> None:
    """A login must not fail over a picture: a download error, or a bad image."""
    await _apply(world, _Fetcher(None, error=OSError("network down")), fill_empty=True)
    await _apply(world, _Fetcher(b"not a picture"), fill_empty=True)

    assert await _avatar(world) is None
    assert await object_paths(world) == set()


async def test_a_picture_uploaded_during_the_download_wins(world: World) -> None:
    """The download is thrown away, and leaves nothing in the store."""
    uploaded: list[Image] = []

    async def upload() -> None:
        uploaded.append(await _uploaded_avatar(world))

    await _apply(world, _Fetcher(_png(_RED), during=upload), fill_empty=True)

    assert await _avatar(world) == uploaded[0]
    assert await object_paths(world) == {uploaded[0].store_path.the_path}


async def test_an_avatar_that_points_at_nothing_is_an_empty_spot(
    world: World,
) -> None:
    """Filled when asked."""
    image = await _uploaded_avatar(world)
    async with world.uow() as uow:
        await uow.get_for(Image).remove(world.domain_context(), image.ref_id)

    await _apply(world, _Fetcher(_png(_RED)), fill_empty=True)

    avatar = await _avatar(world)
    assert avatar is not None
    assert avatar.source == ImageSource.GOOGLE


async def test_a_picture_that_cannot_be_saved_leaves_nothing_in_the_store(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The stored copy is taken back out."""

    async def fail(*_args: object) -> None:
        raise RuntimeError("the database went away")

    monkeypatch.setattr(ReplaceUserAvatarService, "do_it", fail)

    await _apply(world, _Fetcher(_png(_RED)), fill_empty=True)

    assert await _avatar(world) is None
    assert await object_paths(world) == set()
