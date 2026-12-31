"""Tests for what a deployment's license lets it do."""

import pytest
from jupiter.core.licensing.access_state import AccessState
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_the_values() -> None:
    """Exactly these, as the clients know them."""
    assert [v.value for v in AccessState] == ["licensed", "grace", "trial", "read-only"]


@pytest.mark.parametrize("member", list(AccessState))
def test_a_value_is_stored_as_itself(member: AccessState) -> None:
    """And read back."""
    assert stored(member) == member.value
    assert stored_and_read_back(member) is member
