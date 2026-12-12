"""Which way a license was sold."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class LicenseChannel(EnumValue):
    """Which way a license was sold."""

    HOSTED = "hosted"
    SELF_HOSTED = "self-hosted"
