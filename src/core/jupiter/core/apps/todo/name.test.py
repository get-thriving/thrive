"""Tests for the name of a todo task."""

import pytest
from jupiter.core.apps.todo.name import TodoTaskName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = TodoTaskName("Buy milk")

    assert str(name) == "Buy milk"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(TodoTaskName, "  Buy   milk ") == TodoTaskName("Buy milk")


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(TodoTaskName, "   ")
