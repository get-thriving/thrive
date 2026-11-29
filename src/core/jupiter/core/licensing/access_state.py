"""Where a user or an instance stands with its license."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class AccessState(EnumValue):
    """Where a user or an instance stands with its license."""

    # A license is in force.
    LICENSED = "licensed"
    # The license ran out, and its grace period has not.
    GRACE = "grace"
    # No license, and the trial has not ended.
    TRIAL = "trial"
    # No license and no trial. Reading, archiving and removing still work.
    READ_ONLY = "read-only"
