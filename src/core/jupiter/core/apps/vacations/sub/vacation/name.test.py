"""Tests for the name of a vacation."""

import pytest
from jupiter.core.apps.vacations.sub.vacation.name import VacationName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = VacationName("Beach trip")

    assert str(name) == "Beach trip"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(VacationName, "  Beach   trip ") == VacationName("Beach trip")


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(VacationName, "   ")
