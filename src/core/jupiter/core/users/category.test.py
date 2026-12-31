"""Tests for the category of a user."""

import pytest
from jupiter.core.testing.codecs import stored, stored_and_read_back
from jupiter.core.users.category import UserCategory


def test_the_values() -> None:
    """Exactly these, as the clients know them."""
    assert [v.value for v in UserCategory] == ["standard", "app-store-test"]


@pytest.mark.parametrize("member", list(UserCategory))
def test_a_value_is_stored_as_itself(member: UserCategory) -> None:
    """And read back."""
    assert stored(member) == member.value
    assert stored_and_read_back(member) is member
