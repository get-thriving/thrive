"""Tests for loading a device of a user."""

import pytest
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.service.load_for_user import (
    LoadDeviceForUserService,
)
from jupiter.core.users.sub.device.testing.builders import register
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_device_of_the_user_is_loaded(world: World) -> None:
    """By its ref id."""
    device = await register(world)

    async with world.uow() as uow:
        loaded = await LoadDeviceForUserService().do_it(
            uow, world.user_ref_id, device.ref_id
        )

    assert loaded == device


async def test_the_device_of_another_user_is_as_good_as_missing(world: World) -> None:
    """So nobody learns that it is there."""
    device = await register(world)

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await LoadDeviceForUserService().do_it(uow, EntityId("999"), device.ref_id)
