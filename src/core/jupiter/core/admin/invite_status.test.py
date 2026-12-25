"""Tests for where an invite is in its life."""

import pytest
from jupiter.core.admin.invite_status import InviteStatus
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_the_values() -> None:
    """Exactly these, as the clients know them."""
    assert [v.value for v in InviteStatus] == ["pending", "used", "expired", "revoked"]


@pytest.mark.parametrize("member", list(InviteStatus))
def test_a_value_is_stored_as_itself(member: InviteStatus) -> None:
    """And read back."""
    assert stored(member) == member.value
    assert stored_and_read_back(member) is member
