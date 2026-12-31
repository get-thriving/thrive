"""Tests for what was decided about a license."""

import pytest
from jupiter.core.licensing.status import LicenseStatus
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_the_values() -> None:
    """Exactly these, as the clients know them."""
    assert [v.value for v in LicenseStatus] == ["active", "superseded", "revoked"]


@pytest.mark.parametrize("member", list(LicenseStatus))
def test_a_value_is_stored_as_itself(member: LicenseStatus) -> None:
    """And read back."""
    assert stored(member) == member.value
    assert stored_and_read_back(member) is member
