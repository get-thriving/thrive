"""Tests for which nudges a device gets."""

from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettings,
)
from jupiter.core.notifications.notification_kind import NotificationKind
from jupiter.core.notifications.testing.builders import an_address
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId

_CTX = make_domain_context()
_HABITS = NotificationKind.HABITS_OF_THE_DAY
_STREAK = NotificationKind.STREAK_LAST_CALL


def _settings() -> DeviceNotificationSettings:
    return DeviceNotificationSettings.new_device_notification_settings(
        _CTX, EntityId("7"), EntityId("1"), an_address()
    )


def test_a_device_starts_with_every_kind() -> None:
    """It was just turned on there."""
    settings = _settings()

    assert settings.key == settings.raw_key == EntityId("7")
    assert settings.wants(_HABITS)
    assert settings.wants(_STREAK)


def test_a_device_gets_what_is_chosen() -> None:
    """In the order of the kinds, each once."""
    assert _settings().choose(_CTX, [_STREAK, _HABITS, _STREAK]).kinds == [
        _HABITS,
        _STREAK,
    ]
    only_streak = _settings().choose(_CTX, [_STREAK])
    assert only_streak.wants(_STREAK)
    assert not only_streak.wants(_HABITS)


def test_a_disconnected_device_gets_nothing_and_keeps_its_choices() -> None:
    """And has them back once it is connected again."""
    chosen = _settings().choose(_CTX, [_STREAK])

    off = chosen.disconnect(_CTX)
    assert not off.wants(_STREAK)
    back = off.connect(_CTX, an_address("two"))
    assert back.kinds == [_STREAK]
    assert back.push_address == an_address("two")


def test_turning_on_again_keeps_the_choices_unless_there_are_none() -> None:
    """As turning on what then sends nothing would look broken."""
    some = _settings().choose(_CTX, [_STREAK]).turn_on(_CTX, an_address())
    none = _settings().choose(_CTX, []).turn_on(_CTX, an_address())

    assert some.kinds == [_STREAK]
    assert none.kinds == [_HABITS, _STREAK]
