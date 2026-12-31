"""Tests for what an admin sees of one user."""

from jupiter.core.admin.user_details import AdminUserDetails
from jupiter.core.admin.user_summary import AdminUserSummary
from jupiter.core.auth.auth_method import UserAuthMethod
from jupiter.core.users.testing.builders import local_user
from jupiter.core.workspaces.name import WorkspaceName


def test_details_are_made_from_a_user() -> None:
    """The summary, plus the user's settings, sign-ins and workspace."""
    user = local_user("1")

    details = AdminUserDetails.from_user(
        user, [UserAuthMethod.LOCAL, UserAuthMethod.GOOGLE], WorkspaceName("Work")
    )

    assert details.summary == AdminUserSummary.from_user(user)
    assert details.timezone == user.timezone
    assert details.verified is True
    assert details.linked_auth_methods == [UserAuthMethod.LOCAL, UserAuthMethod.GOOGLE]
    assert details.feature_flags == user.feature_flags
    assert details.workspace_name == WorkspaceName("Work")
