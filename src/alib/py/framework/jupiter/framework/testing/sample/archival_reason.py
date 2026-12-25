"""Why something of the sample domain was archived."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class ArchivalReason(EnumValue):
    """Why something was put away."""

    CLOSED = "closed"
    WORN_OUT = "worn-out"
