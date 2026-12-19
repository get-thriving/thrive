"""Tests for where an OAuth grant is in its life."""

import pytest
from jupiter.core.machine_access.sub.oauth_grant.oauth_grant_status import (
    OAuthGrantStatus,
)
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_a_grant_is_pending_active_expired_or_revoked() -> None:
    """Nothing else."""
    assert [status.value for status in OAuthGrantStatus] == [
        "pending",
        "active",
        "expired",
        "revoked",
    ]


@pytest.mark.parametrize("status", list(OAuthGrantStatus))
def test_a_status_is_stored_as_its_value(status: OAuthGrantStatus) -> None:
    """And read back."""
    assert stored(status) == status.value
    assert stored_and_read_back(status) is status
