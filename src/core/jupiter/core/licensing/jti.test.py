"""Tests for the id of a license."""

import uuid

import pytest
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_new_ids_are_random_uuids() -> None:
    """Never the same twice."""
    first = LicenseJti.new_jti()

    assert first != LicenseJti.new_jti()
    assert uuid.UUID(str(first)).version == 4


@pytest.mark.parametrize("raw", ["a", "lic_2026.01:x-y", "x" * 64])
def test_an_id_is_stored_and_read_back(raw: str) -> None:
    """Letters, digits and . _ : -, up to 64 of them."""
    jti = LicenseJti(raw)

    assert stored(jti) == raw
    assert stored_and_read_back(jti) == jti
    assert read(LicenseJti, f" {raw} ") == jti


@pytest.mark.parametrize("raw", ["", "x" * 65, "has space", "slash/no", "é"])
def test_a_bad_id_is_refused(raw: str) -> None:
    """Empty, too long, or with other characters."""
    with pytest.raises(InputValidationError):
        LicenseJti(raw)
