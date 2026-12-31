"""Tests for the role of a user."""

import pytest
from jupiter.core.testing.codecs import stored, stored_and_read_back
from jupiter.core.users.role import UserRole


def test_the_values() -> None:
    """Exactly these, as the clients know them."""
    assert [v.value for v in UserRole] == ["standard", "admin"]


@pytest.mark.parametrize("member", list(UserRole))
def test_a_value_is_stored_as_itself(member: UserRole) -> None:
    """And read back."""
    assert stored(member) == member.value
    assert stored_and_read_back(member) is member
