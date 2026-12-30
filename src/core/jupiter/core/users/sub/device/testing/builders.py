"""Builders for the devices of a user."""

from jupiter.core.app import AppDistribution, AppPlatform, AppShell, AppVersion
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.device_id import DeviceId
from jupiter.core.users.sub.device.name import DeviceName
from jupiter.core.users.sub.device.root import Device
from jupiter.core.users.sub.device.use_case.find import (
    DeviceFindArgs,
    DeviceFindUseCase,
)
from jupiter.core.users.sub.device.use_case.register import (
    DeviceRegisterArgs,
    DeviceRegisterUseCase,
)
from jupiter.framework.base.entity_id import EntityId

A_BROWSER = DeviceId("11111111-1111-4111-8111-111111111111")
ANOTHER_BROWSER = DeviceId("22222222-2222-4222-8222-222222222222")
A_PHONE = DeviceId("a" * 64)


def a_browser_registering(
    device_id: DeviceId = A_BROWSER,
    default_name: str = "Chrome on Windows",
    app_version: str = "1.4.0",
) -> DeviceRegisterArgs:
    """What the web UI says when it opens in a browser."""
    return DeviceRegisterArgs(
        device_id=device_id,
        previous_device_id=None,
        default_name=DeviceName(default_name),
        app_shell=AppShell.BROWSER,
        app_platform=AppPlatform.DESKTOP_WINDOWS,
        app_distribution=AppDistribution.WEB,
        app_version=AppVersion(app_version),
    )


def an_iphone_app_registering(
    device_id: DeviceId = A_PHONE,
    previous_device_id: DeviceId | None = None,
) -> DeviceRegisterArgs:
    """What the web UI says when it opens in the iPhone app."""
    return DeviceRegisterArgs(
        device_id=device_id,
        previous_device_id=previous_device_id,
        default_name=DeviceName("Thrive on iPhone"),
        app_shell=AppShell.MOBILE_CAPACITOR,
        app_platform=AppPlatform.MOBILE_IOS,
        app_distribution=AppDistribution.APP_STORE,
        app_version=AppVersion("1.4.0"),
    )


async def register(
    world: World,
    args: DeviceRegisterArgs | None = None,
    as_user: EntityId | None = None,
) -> Device:
    """Register a device, a browser unless told otherwise."""
    result = await world.execute(
        DeviceRegisterUseCase, args or a_browser_registering(), as_user=as_user
    )
    return result.device


async def devices_of(world: World, as_user: EntityId | None = None) -> list[Device]:
    """The devices in the list of a user."""
    result = await world.execute(DeviceFindUseCase, DeviceFindArgs(), as_user=as_user)
    return result.devices
