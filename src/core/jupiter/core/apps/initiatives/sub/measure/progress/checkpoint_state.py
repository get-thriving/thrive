"""How one checkpoint went."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class InitiativeCheckpointState(EnumValue):
    """How one checkpoint went."""

    REACHED = "reached"
    MISSED = "missed"
    SKIPPED = "skipped"  # its day passed, with nothing due to judge it by
    NEXT = "next"
    LATER = "later"
