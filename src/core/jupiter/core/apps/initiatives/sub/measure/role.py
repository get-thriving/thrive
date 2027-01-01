"""The role something has in an initiative."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class InitiativeMeasureRole(EnumValue):
    """The role something has in an initiative."""

    OUTCOME = "outcome"  # what should be true at the end
    EFFORT = "effort"  # what is done to get there
