"""What came of a nudge on one device."""

from jupiter.core.notifications.notification_delivery_status import (
    NotificationDeliveryStatus,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.value import CompositeValue, value


@value
class NotificationDelivery(CompositeValue):
    """What came of a nudge on one device."""

    # The device may be gone by the time anyone reads this.
    device_ref_id: EntityId
    status: NotificationDeliveryStatus
