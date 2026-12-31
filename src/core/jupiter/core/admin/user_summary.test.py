"""Tests for what an admin sees of a user in a list."""

from jupiter.core.admin.user_summary import AdminUserSummary
from jupiter.core.auth.auth_method import UserAuthMethod
from jupiter.core.users.role import UserRole
from jupiter.core.users.testing.builders import local_user


def test_a_summary_is_made_from_a_user() -> None:
    """With only the fields an admin may see."""
    user = local_user("1", role=UserRole.ADMIN)

    summary = AdminUserSummary.from_user(user)

    assert summary == AdminUserSummary(
        ref_id=user.ref_id,
        name=user.name,
        email_address=user.email_address,
        role=UserRole.ADMIN,
        auth_sign_up_method=UserAuthMethod.LOCAL,
        created_time=user.created_time,
    )
