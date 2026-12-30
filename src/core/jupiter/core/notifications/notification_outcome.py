"""What was decided about a nudge."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class NotificationOutcome(EnumValue):
    """What was decided about a nudge."""

    # There was something to say, and it was sent to the devices that want it.
    NUDGED = "nudged"
    NOTHING_TO_SAY = "nothing-to-say"
