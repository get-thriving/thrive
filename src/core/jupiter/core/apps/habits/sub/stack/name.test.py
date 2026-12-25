"""Tests for the name of a habit stack."""

import pytest
from jupiter.core.apps.habits.sub.stack.name import HabitStackName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = HabitStackName("Morning routine")

    assert str(name) == "Morning routine"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(HabitStackName, " Morning   routine") == HabitStackName(
        "Morning routine"
    )


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(HabitStackName, "")
