"""Tests for renaming a device of the user."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.name import DeviceName
from jupiter.core.users.sub.device.testing.builders import devices_of, register
from jupiter.core.users.sub.device.use_case.rename import (
    DeviceRenameArgs,
    DeviceRenameUseCase,
)
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_new_name_outlives_the_next_registering(world: World) -> None:
    """Which would otherwise put back what the device calls itself."""
    device = await register(world)

    await world.execute(
        DeviceRenameUseCase, DeviceRenameArgs(device.ref_id, DeviceName("Work laptop"))
    )
    world.time.advance(days=1)
    await register(world)

    assert [d.name for d in await devices_of(world)] == [DeviceName("Work laptop")]


async def test_nobody_renames_the_device_of_another(world: World) -> None:
    """It is not found, and keeps its name."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    device = await register(world)

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            DeviceRenameUseCase,
            DeviceRenameArgs(device.ref_id, DeviceName("Mine")),
            as_user=grace,
        )

    assert await devices_of(world) == [device]
