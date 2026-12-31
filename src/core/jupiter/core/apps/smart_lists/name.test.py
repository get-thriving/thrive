"""Tests for the name of a smart list."""

import pytest
from jupiter.core.apps.smart_lists.name import SmartListName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = SmartListName("Books to read")

    assert str(name) == "Books to read"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(SmartListName, "  Books   to read ") == SmartListName("Books to read")


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(SmartListName, "   ")
