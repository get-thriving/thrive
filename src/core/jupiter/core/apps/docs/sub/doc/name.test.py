"""Tests for the name of a doc."""

import pytest
from jupiter.core.apps.docs.sub.doc.name import DocName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = DocName("Pancakes for Sunday")

    assert str(name) == "Pancakes for Sunday"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(DocName, " Pancakes   for Sunday") == DocName("Pancakes for Sunday")


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(DocName, "  ")
