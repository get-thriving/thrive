"""Who a license is held by."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class LicenseHolderKind(EnumValue):
    """Who a license is held by."""

    # One user. This is how hosted licenses work.
    USER = "user"
    # The whole instance, whoever its users are. This is how self-hosted ones work.
    INSTANCE = "instance"
