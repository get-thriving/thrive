"""Tests for the id of a license signing key."""

import pytest
from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize("raw", ["prod-1", "dev-1", "a", "k" * 32])
def test_a_key_id_is_stored_and_read_back(raw: str) -> None:
    """Lowercase letters, digits and -, up to 32 of them."""
    kid = LicenseKid(raw)

    assert str(kid) == raw
    assert stored(kid) == raw
    assert stored_and_read_back(kid) == kid
    assert read(LicenseKid, f" {raw} ") == kid


@pytest.mark.parametrize("raw", ["", "k" * 33, "-prod", "Prod-1", "prod_1"])
def test_a_bad_key_id_is_refused(raw: str) -> None:
    """Empty, too long, starting with a dash, or with other characters."""
    with pytest.raises(InputValidationError):
        LicenseKid(raw)
