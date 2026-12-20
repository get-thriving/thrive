"""Tests for the name of a chore stack."""

import pytest
from jupiter.core.apps.chores.sub.stack.name import ChoreStackName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = ChoreStackName("Saturday cleaning")

    assert str(name) == "Saturday cleaning"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(ChoreStackName, " Saturday   cleaning") == ChoreStackName(
        "Saturday cleaning"
    )


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(ChoreStackName, "")
