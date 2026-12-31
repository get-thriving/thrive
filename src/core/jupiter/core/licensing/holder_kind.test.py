"""Tests for who holds a license."""

import pytest
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_the_values() -> None:
    """Exactly these, as the clients know them."""
    assert [v.value for v in LicenseHolderKind] == ["user", "instance"]


@pytest.mark.parametrize("member", list(LicenseHolderKind))
def test_a_value_is_stored_as_itself(member: LicenseHolderKind) -> None:
    """And read back."""
    assert stored(member) == member.value
    assert stored_and_read_back(member) is member
