"""Tests for the name of an occasion."""

import pytest
from jupiter.core.apps.prm.sub.person.sub.occasion.name import OccasionName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = OccasionName("Wedding anniversary")

    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """And is not empty."""
    assert read(OccasionName, " Wedding  anniversary") == OccasionName(
        "Wedding anniversary"
    )
    with pytest.raises(InputValidationError):
        read(OccasionName, "")
