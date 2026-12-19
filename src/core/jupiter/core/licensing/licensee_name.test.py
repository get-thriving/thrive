"""Tests for the name a license is made out to."""

import pytest
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As its text, without spaces around it."""
    name = LicenseeName("Acme Ltd")

    assert str(name) == "Acme Ltd"
    assert stored(name) == "Acme Ltd"
    assert stored_and_read_back(name) == name
    assert read(LicenseeName, "  Acme Ltd ") == name


def test_a_name_has_at_most_200_characters() -> None:
    """200 is fine, 201 is too many."""
    LicenseeName("x" * 200)
    with pytest.raises(InputValidationError):
        LicenseeName("x" * 201)


def test_a_name_is_not_empty() -> None:
    """Not even once its spaces are gone."""
    with pytest.raises(InputValidationError):
        read(LicenseeName, "   ")
