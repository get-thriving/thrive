"""Tests for the name of an API key."""

import pytest
from jupiter.core.machine_access.sub.api_key.name import APIKeyName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = APIKeyName("Laptop")

    assert str(name) == "Laptop"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(APIKeyName, "  Work   laptop ") == APIKeyName("Work laptop")


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(APIKeyName, "   ")
