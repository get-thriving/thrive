"""Whether a device gets nudges, and where."""

import pytest
from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettings,
)
from jupiter.core.notifications.testing.builders import an_address
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId

_CTX = make_domain_context()


def _settings() -> DeviceNotificationSettings:
    return DeviceNotificationSettings.new_device_notification_settings(
        _CTX, EntityId("7"), EntityId("1"), an_address()
    )


def test_a_device_starts_on() -> None:
    """It was just turned on there."""
    settings = _settings()

    assert settings.key == settings.raw_key == EntityId("7")
    assert settings.is_on
    assert settings.push_address == an_address()


def test_switching_a_device_off_keeps_its_address() -> None:
    """So it can be switched on again from anywhere."""
    off = _settings().switch(_CTX, is_on=False)
    assert not off.is_on
    assert off.push_address == an_address()

    assert off.switch(_CTX, is_on=True) == _settings()


@pytest.mark.parametrize("is_on", [True, False])
def test_a_device_that_is_back_is_on_or_off_as_it_was(is_on: bool) -> None:
    """Being disconnected is not the user's choice."""
    away = _settings().switch(_CTX, is_on=is_on).disconnect(_CTX)
    assert away.push_address is None
    assert away.is_on == is_on

    back = away.connect(_CTX, an_address("two"))
    assert back.push_address == an_address("two")
    assert back.is_on == is_on


def test_turning_on_again_switches_on() -> None:
    """At the address it comes with."""
    again = _settings().switch(_CTX, is_on=False).turn_on(_CTX, an_address("two"))

    assert again.is_on
    assert again.push_address == an_address("two")
