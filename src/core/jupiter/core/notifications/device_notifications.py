"""Which nudges a device gets, as its user sees it."""

from jupiter.core.notifications.notification_kind import NotificationKind
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.value import CompositeValue, value


@value
class DeviceNotifications(CompositeValue):
    """Which nudges a device gets, as its user sees it: without where they are sent."""

    device_ref_id: EntityId
    kinds: list[NotificationKind]
    # Whether there is somewhere to send them to. There isn't once the user logged out
    # there, or the browser or phone stopped taking them.
    is_connected: bool
