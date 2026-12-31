"""Tests for a device of a user."""

import pytest
from jupiter.core.app import AppDistribution, AppPlatform, AppShell, AppVersion
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.users.sub.device.device_id import DeviceId
from jupiter.core.users.sub.device.name import DeviceName
from jupiter.core.users.sub.device.root import Device
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError

_ID = DeviceId("1" * 32)


def _device(app_shell: AppShell = AppShell.BROWSER) -> Device:
    return Device.new_device(
        make_domain_context(),
        user_ref_id=EntityId("1"),
        device_id=_ID,
        default_name=DeviceName("Chrome on Mac"),
        app_shell=app_shell,
        app_platform=AppPlatform.DESKTOP_MACOS,
        app_distribution=AppDistribution.WEB,
        app_version=AppVersion("1.4.0"),
        today=ADate.from_components(2026, 6, 15),
    )


def _seen_again(device: Device, app_shell: AppShell = AppShell.PWA) -> Device:
    return device.see_again(
        make_domain_context(),
        device_id=DeviceId("2" * 32),
        default_name=DeviceName("Thrive web app on Mac"),
        app_shell=app_shell,
        app_platform=AppPlatform.DESKTOP_MACOS,
        app_distribution=AppDistribution.WEB,
        app_version=AppVersion("1.5.0"),
        today=ADate.from_components(2026, 6, 17),
    )


@pytest.mark.parametrize(
    "app_shell",
    [
        AppShell.BROWSER,
        AppShell.PWA,
        AppShell.DESKTOP_ELECTRON,
        AppShell.MOBILE_CAPACITOR,
    ],
)
def test_what_runs_the_web_ui_is_a_device(app_shell: AppShell) -> None:
    """It starts with the name it was given."""
    device = _device(app_shell)

    assert device.name == DeviceName("Chrome on Mac")
    assert not device.has_chosen_name
    assert device.app_shell == app_shell


@pytest.mark.parametrize("app_shell", [AppShell.CLI, AppShell.API, AppShell.MCP])
def test_the_rest_are_not_devices(app_shell: AppShell) -> None:
    """Neither as a new one, nor as what one became."""
    with pytest.raises(InputValidationError, match="not a device"):
        _device(app_shell)
    with pytest.raises(InputValidationError, match="not a device"):
        _seen_again(_device(), app_shell)


def test_a_device_seen_again_is_what_it_is_now() -> None:
    """With the name that goes with it."""
    device = _seen_again(_device())

    assert device.device_id == DeviceId("2" * 32)
    assert device.name == DeviceName("Thrive web app on Mac")
    assert device.app_shell == AppShell.PWA
    assert device.app_version == AppVersion("1.5.0")
    assert device.last_seen_on == ADate.from_components(2026, 6, 17)


def test_a_name_the_user_chose_stays() -> None:
    """Whatever the device becomes."""
    renamed = _device().rename(make_domain_context(), DeviceName("The big one"))

    assert _seen_again(renamed).name == DeviceName("The big one")
