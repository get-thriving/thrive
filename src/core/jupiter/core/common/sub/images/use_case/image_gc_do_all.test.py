"""Tests for removing the objects in the image store that no row names."""

import time

from jupiter.core.common.sub.images.testing.builders import (
    object_paths,
    put_object,
    store_image,
    the_users_link,
)
from jupiter.core.common.sub.images.use_case.image_gc_do_all import (
    ImageGcDoAllArgs,
    ImageGcDoAllUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.timestamp import Timestamp

_DAY = 24 * 60 * 60


async def test_old_objects_no_row_names_are_removed(world: World) -> None:
    """Those with a row stay."""
    await store_image(world, the_users_link(world), "kept.webp")
    await put_object(world, "orphan.webp")
    world.time.set(Timestamp.from_unix_timestamp(int(time.time()) + 2 * _DAY))

    await world.execute(ImageGcDoAllUseCase, ImageGcDoAllArgs())

    assert await object_paths(world) == {"kept.webp"}


async def test_young_objects_may_still_get_their_row(world: World) -> None:
    """They are left for a later run."""
    await store_image(world, the_users_link(world), "kept.webp")
    await put_object(world, "young.webp")
    world.time.set(Timestamp.from_unix_timestamp(int(time.time())))

    await world.execute(ImageGcDoAllUseCase, ImageGcDoAllArgs())

    assert await object_paths(world) == {"kept.webp", "young.webp"}
