"""The role of a user on a deployment."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class UserRole(EnumValue):
    """The role of a user on a deployment.

    Different from the category, which marks app store review accounts. The
    role says what a user may do, and is checked through the annotation on a use
    case. On hosted deployments it grants nothing.
    """

    STANDARD = "standard"
    ADMIN = "admin"
