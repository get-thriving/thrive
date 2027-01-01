"""How an outcome or an effort is going."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class InitiativeProgressState(EnumValue):
    """How an outcome or an effort is going."""

    NOT_STARTED = "not-started"  # nothing to judge yet
    NO_DATA = "no-data"  # a metric with no entries, or nothing was due by the end
    ON_TRACK = "on-track"
    BEHIND = "behind"
    HOLDING = "holding"  # a metric that got there, and is to stay for a while
    REACHED = "reached"
    MISSED = "missed"
