"""What an admin sees about a user in a list."""

from jupiter.core.auth.auth_method import UserAuthMethod
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.value import CompositeValue, value


@value
class AdminUserSummary(CompositeValue):
    """What an admin sees about a user in a list.

    Made for the admin, so that a field added to the user is never shown to an
    admin by accident.
    """

    ref_id: EntityId
    name: UserName
    email_address: EmailAddress
    role: UserRole
    auth_sign_up_method: UserAuthMethod
    created_time: Timestamp

    @staticmethod
    def from_user(user: User) -> "AdminUserSummary":
        """Build the summary of a user."""
        return AdminUserSummary(
            ref_id=user.ref_id,
            name=user.name,
            email_address=user.email_address,
            role=user.role,
            auth_sign_up_method=user.auth_sign_up_method,
            created_time=user.created_time,
        )
