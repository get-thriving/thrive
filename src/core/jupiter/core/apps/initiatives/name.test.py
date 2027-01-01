"""Tests for the name of an initiative."""

import pytest
from jupiter.core.apps.initiatives.name import InitiativeName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = InitiativeName("Read the famous plays")

    assert str(name) == "Read the famous plays"
    assert stored_and_read_back(name) == name


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(InitiativeName, "   ")
