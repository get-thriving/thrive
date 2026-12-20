"""Tests for the name of a habit."""

import pytest
from jupiter.core.apps.habits.sub.habit.name import HabitName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = HabitName("Read a book")

    assert str(name) == "Read a book"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(HabitName, " Read  a   book ") == HabitName("Read a book")


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(HabitName, "   ")
