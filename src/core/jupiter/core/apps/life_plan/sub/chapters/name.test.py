"""Tests for the name of a life plan chapter."""

import pytest
from jupiter.core.apps.life_plan.sub.chapters.name import ChapterName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = ChapterName("University")

    assert str(name) == "University"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(ChapterName, "  University ") == ChapterName("University")


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(ChapterName, "   ")
