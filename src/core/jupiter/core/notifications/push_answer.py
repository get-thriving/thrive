"""What came of a push."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class PushAnswer(EnumValue):
    """What came of a push."""

    # The push service took it. Whether it got to the device, nobody tells us.
    SENT = "sent"
    # Nothing answers at that address anymore.
    DEVICE_GONE = "device-gone"
    # It didn't work this time.
    TRY_AGAIN = "try-again"
