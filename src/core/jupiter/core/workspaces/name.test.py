"""Tests for the name of a workspace."""

import pytest
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.core.workspaces.name import WorkspaceName
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = WorkspaceName("Work")

    assert str(name) == "Work"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(WorkspaceName, "  Work   too ") == WorkspaceName("Work too")


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(WorkspaceName, "   ")
