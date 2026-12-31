"""Builders for users, with no database."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.features import UserFeatureFlagsControls
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME


def local_user(
    ref_id: str,
    role: UserRole = UserRole.STANDARD,
    name: str = "Ada",
    at: Timestamp = DEFAULT_TEST_TIME,
) -> User:
    """A verified user who signs in locally, created at the tests' time, with ``ref_id``."""
    user = User.new_standard_user_local(
        ctx=make_domain_context(at),
        role=role,
        email_address=EmailAddress(f"{name.lower()}{ref_id}@example.com"),
        name=UserName(name),
        feature_flag_controls=UserFeatureFlagsControls(controls={}),
        feature_flags={},
        verified=True,
    )
    return user.assign_ref_id(EntityId(ref_id))
