"""Tests for the name of a life plan goal."""

import pytest
from jupiter.core.apps.life_plan.sub.goals.name import GoalName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = GoalName("Run a marathon")

    assert str(name) == "Run a marathon"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(GoalName, "  Run   a   marathon ") == GoalName("Run a marathon")


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(GoalName, "   ")
