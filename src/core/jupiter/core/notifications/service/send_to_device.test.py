"""Tests for sending a nudge to a device."""

from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.service.send_to_device import SendToDeviceService
from jupiter.core.notifications.testing.builders import (
    a_notification,
    an_address,
    settings_of,
    turn_on,
)
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.root import Device


async def _send(world: World, device: Device, address: str = "one") -> PushAnswer:
    return await SendToDeviceService(
        world.ports.domain_storage_engine, world.notification_sender
    ).do_it(
        world.domain_context(), device.ref_id, an_address(address), a_notification()
    )


async def test_it_goes_to_the_address(world: World) -> None:
    """And the device keeps it."""
    device = await turn_on(world)

    assert await _send(world, device) == PushAnswer.SENT

    assert world.notification_sender.sent == [(an_address(), a_notification())]
    settings = await settings_of(world, device)
    assert settings is not None
    assert settings.push_address == an_address()


async def test_the_address_of_a_device_that_is_gone_is_forgotten(world: World) -> None:
    """What the user chose for it is not."""
    device = await turn_on(world)
    before = await settings_of(world, device)
    world.notification_sender.answers = [PushAnswer.DEVICE_GONE]

    assert await _send(world, device) == PushAnswer.DEVICE_GONE

    after = await settings_of(world, device)
    assert before is not None
    assert after is not None
    assert after.push_address is None
    assert after.kinds == before.kinds


async def test_an_address_the_device_got_since_is_kept(world: World) -> None:
    """It was the old one that nothing answers at."""
    device = await turn_on(world, "two")
    world.notification_sender.answers = [PushAnswer.DEVICE_GONE]

    await _send(world, device, "one")

    settings = await settings_of(world, device)
    assert settings is not None
    assert settings.push_address == an_address("two")
