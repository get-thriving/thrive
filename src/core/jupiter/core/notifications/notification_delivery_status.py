"""How far a nudge got with a device."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class NotificationDeliveryStatus(EnumValue):
    """How far a nudge got with a device."""

    # We were about to send it. It stays so if we stopped halfway, and since it may
    # have been sent, it is not sent again.
    TRIED = "tried"
    SENT = "sent"
    DEVICE_GONE = "device-gone"
    # The one state that is sent again.
    TO_TRY_AGAIN = "to-try-again"
