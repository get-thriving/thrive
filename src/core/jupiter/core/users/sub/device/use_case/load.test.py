"""Tests for loading a device of the user."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.testing.builders import register
from jupiter.core.users.sub.device.use_case.load import (
    DeviceLoadArgs,
    DeviceLoadUseCase,
)
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_loads_a_device_of_the_user_alone(world: World) -> None:
    """Somebody else's is not found."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    device = await register(world)

    result = await world.execute(DeviceLoadUseCase, DeviceLoadArgs(device.ref_id))
    assert result.device == device

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            DeviceLoadUseCase, DeviceLoadArgs(device.ref_id), as_user=grace
        )
