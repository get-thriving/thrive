"""What a nudge is about."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class NotificationKind(EnumValue):
    """What a nudge is about, each sent at a time of its own (ADR 0032)."""

    # Habits due today are still open.
    HABITS_OF_THE_DAY = "habits-of-the-day"
    # A streak ends tonight.
    STREAK_LAST_CALL = "streak-last-call"
