"""Tests for the ways a user can sign in."""

import pytest
from jupiter.core.auth.auth_method import UserAuthMethod
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_a_user_signs_in_with_a_password_google_or_apple() -> None:
    """Nothing else."""
    assert [method.value for method in UserAuthMethod] == ["local", "google", "apple"]


@pytest.mark.parametrize("method", list(UserAuthMethod))
def test_a_method_is_stored_as_its_value(method: UserAuthMethod) -> None:
    """And read back."""
    assert stored(method) == method.value
    assert stored_and_read_back(method) is method
