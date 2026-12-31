"""What an admin sees about one user."""

from jupiter.core.admin.user_summary import AdminUserSummary
from jupiter.core.auth.auth_method import UserAuthMethod
from jupiter.core.common.timezone import Timezone
from jupiter.core.features import UserFeatureFlags
from jupiter.core.users.root import User
from jupiter.core.workspaces.name import WorkspaceName
from jupiter.framework.value import CompositeValue, value


@value
class AdminUserDetails(CompositeValue):
    """What an admin sees about one user: the summary and a little more."""

    summary: AdminUserSummary
    timezone: Timezone
    verified: bool
    linked_auth_methods: list[UserAuthMethod]
    feature_flags: UserFeatureFlags
    workspace_name: WorkspaceName

    @staticmethod
    def from_user(
        user: User,
        linked_auth_methods: list[UserAuthMethod],
        workspace_name: WorkspaceName,
    ) -> "AdminUserDetails":
        """Build the details of a user."""
        return AdminUserDetails(
            summary=AdminUserSummary.from_user(user),
            timezone=user.timezone,
            verified=user.verified,
            linked_auth_methods=linked_auth_methods,
            feature_flags=user.feature_flags,
            workspace_name=workspace_name,
        )
