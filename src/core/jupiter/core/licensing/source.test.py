"""Tests for where a license came from."""

import pytest
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_the_values() -> None:
    """Exactly these, as the clients know them."""
    assert [v.value for v in LicenseSource] == ["initial", "stripe", "manual", "upload"]


@pytest.mark.parametrize("member", list(LicenseSource))
def test_a_value_is_stored_as_itself(member: LicenseSource) -> None:
    """And read back."""
    assert stored(member) == member.value
    assert stored_and_read_back(member) is member
