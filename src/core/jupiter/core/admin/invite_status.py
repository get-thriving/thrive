"""Where an invite is in its life."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class InviteStatus(EnumValue):
    """Where an invite is in its life."""

    # Someone can still sign up with it.
    PENDING = "pending"
    # Someone signed up with it.
    USED = "used"
    # It ran out without being used.
    EXPIRED = "expired"
    # An admin took it back before it was used.
    REVOKED = "revoked"
