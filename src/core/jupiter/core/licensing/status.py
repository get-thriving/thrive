"""What was decided about an installed license."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class LicenseStatus(EnumValue):
    """What was decided about an installed license.

    Only decisions are stored. Whether an active license is current, in grace or
    expired is worked out from its dates when it is read.
    """

    ACTIVE = "active"
    # A newer license took its place.
    SUPERSEDED = "superseded"
    # Taken back, for example after a refund.
    REVOKED = "revoked"
