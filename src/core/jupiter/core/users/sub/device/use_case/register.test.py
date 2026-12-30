"""Tests for registering the device the user is on."""

from jupiter.core.app import AppVersion
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.name import DeviceName
from jupiter.core.users.sub.device.testing.builders import (
    A_BROWSER,
    A_PHONE,
    ANOTHER_BROWSER,
    a_browser_registering,
    an_iphone_app_registering,
    devices_of,
    register,
)
from jupiter.core.users.testing.timezones import SYDNEY, SYDNEY_MORNING, move_to
from jupiter.framework.base.adate import ADate


async def test_a_new_device_gets_in_the_list(world: World) -> None:
    """With the name it came with."""
    device = await register(world)

    assert device.name == DeviceName("Chrome on Windows")
    assert await devices_of(world) == [device]


async def test_a_device_seen_again_is_the_same_one(world: World) -> None:
    """On its new version, and seen today."""
    first = await register(world)
    world.time.advance(days=3)

    again = await register(world, a_browser_registering(app_version="1.5.0"))

    assert again.ref_id == first.ref_id
    assert again.app_version == AppVersion("1.5.0")
    assert again.last_seen_on == first.last_seen_on.add_days(3)
    assert again.created_time == first.created_time
    assert await devices_of(world) == [again]


async def test_two_browsers_are_two_devices(world: World) -> None:
    """Even when they call themselves the same."""
    await register(world)
    await register(world, a_browser_registering(ANOTHER_BROWSER))

    assert {d.device_id for d in await devices_of(world)} == {
        A_BROWSER,
        ANOTHER_BROWSER,
    }


async def test_an_app_that_starts_sending_its_own_id_stays_one_device(
    world: World,
) -> None:
    """The device it was by its cookie takes the new id."""
    before = await register(world, an_iphone_app_registering(A_BROWSER))

    after = await register(
        world, an_iphone_app_registering(A_PHONE, previous_device_id=A_BROWSER)
    )

    assert after.ref_id == before.ref_id
    assert after.device_id == A_PHONE
    assert await devices_of(world) == [after]


async def test_a_device_in_the_list_under_both_ids_is_there_once(world: World) -> None:
    """The one with the app's own id stays."""
    await register(world, an_iphone_app_registering(A_BROWSER))
    own = await register(world, an_iphone_app_registering(A_PHONE))

    await register(
        world, an_iphone_app_registering(A_PHONE, previous_device_id=A_BROWSER)
    )

    assert [d.ref_id for d in await devices_of(world)] == [own.ref_id]


async def test_an_old_id_that_is_not_known_or_the_same_changes_nothing(
    world: World,
) -> None:
    """The device is new, and then itself."""
    for previous in (ANOTHER_BROWSER, A_PHONE):
        await register(
            world, an_iphone_app_registering(A_PHONE, previous_device_id=previous)
        )

    assert [d.device_id for d in await devices_of(world)] == [A_PHONE]


async def test_the_day_is_the_users(world: World) -> None:
    """The morning of the 1st in Sydney is still the 30th in UTC."""
    await move_to(world, SYDNEY)
    world.time.set(SYDNEY_MORNING)

    device = await register(world)

    assert device.last_seen_on == ADate.from_components(2026, 7, 1)
