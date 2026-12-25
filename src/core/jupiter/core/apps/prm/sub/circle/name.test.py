"""Tests for the name of a circle."""

import pytest
from jupiter.core.apps.prm.sub.circle.name import CircleName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = CircleName("Close friends")

    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """And is not empty."""
    assert read(CircleName, "  Close   friends ") == CircleName("Close friends")
    with pytest.raises(InputValidationError):
        read(CircleName, "  ")
