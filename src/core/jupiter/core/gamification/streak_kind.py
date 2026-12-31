"""The kind of a streak."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class StreakKind(EnumValue):
    """What has to be done on a day for it to count in a streak."""

    # Any inbox task is marked done.
    ANY_TASK = "any-task"
    # The inbox task of any habit is marked done.
    ANY_HABIT = "any-habit"
