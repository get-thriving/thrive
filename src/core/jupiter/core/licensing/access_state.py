"""Where a user or an instance stands with its license."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class AccessState(EnumValue):
    """Where a user or an instance stands with its license."""

    # A license is in force.
    LICENSED = "licensed"
    # The license ran out, and its grace period has not.
    GRACE = "grace"
    # The initial license is in force, which lasts 30 days.
    TRIAL = "trial"
    # No license in force. Reading, archiving and removing still work.
    READ_ONLY = "read-only"
