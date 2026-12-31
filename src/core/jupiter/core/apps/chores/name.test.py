"""Tests for the name of a chore."""

import pytest
from jupiter.core.apps.chores.name import ChoreName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = ChoreName("Water the plants")

    assert str(name) == "Water the plants"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(ChoreName, " Water  the plants ") == ChoreName("Water the plants")


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(ChoreName, "   ")
