"""Tests for the name of a smart list item."""

import pytest
from jupiter.core.apps.smart_lists.sub.item.name import SmartListItemName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = SmartListItemName("Dune to read")

    assert str(name) == "Dune to read"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(SmartListItemName, "  Dune   to read ") == SmartListItemName(
        "Dune to read"
    )


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(SmartListItemName, "   ")
