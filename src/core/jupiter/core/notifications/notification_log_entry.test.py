"""Tests for what was decided about a nudge."""

from jupiter.core.notifications.notification_delivery import NotificationDelivery
from jupiter.core.notifications.notification_delivery_status import (
    NotificationDeliveryStatus,
)
from jupiter.core.notifications.notification_kind import NotificationKind
from jupiter.core.notifications.notification_log_entry import NotificationLogEntry
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId

_CTX = make_domain_context()
_ONE, _TWO, _THREE = EntityId("1"), EntityId("2"), EntityId("3")


def test_devices_go_from_tried_to_what_came_of_it() -> None:
    """And only those to try again are tried again."""
    entry = NotificationLogEntry.new_nudge(
        _CTX,
        EntityId("9"),
        NotificationKind.STREAK_LAST_CALL,
        ADate.from_str("2026-06-15"),
        [_ONE, _TWO, _THREE],
    )
    assert entry.to_try_again == frozenset()

    answered = (
        entry.note_answer(_CTX, _ONE, PushAnswer.SENT)
        .note_answer(_CTX, _TWO, PushAnswer.TRY_AGAIN)
        .note_answer(_CTX, _THREE, PushAnswer.DEVICE_GONE)
    )
    assert answered.to_try_again == {_TWO}

    again = answered.try_again(_CTX, [_TWO])
    assert again.deliveries == [
        NotificationDelivery(_ONE, NotificationDeliveryStatus.SENT),
        NotificationDelivery(_TWO, NotificationDeliveryStatus.TRIED),
        NotificationDelivery(_THREE, NotificationDeliveryStatus.DEVICE_GONE),
    ]
    assert again.raw_key == entry.key
