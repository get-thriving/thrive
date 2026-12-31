"""Tests for where a license is for."""

import pytest
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_the_values() -> None:
    """Exactly these, as the clients know them."""
    assert [v.value for v in LicenseChannel] == ["hosted", "self-hosted"]


@pytest.mark.parametrize("member", list(LicenseChannel))
def test_a_value_is_stored_as_itself(member: LicenseChannel) -> None:
    """And read back."""
    assert stored(member) == member.value
    assert stored_and_read_back(member) is member
