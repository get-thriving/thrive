"""Tests for the name of a travel wish."""

import pytest
from jupiter.core.apps.vacations.sub.travel_wish.name import TravelWishName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = TravelWishName("Kyoto trip")

    assert str(name) == "Kyoto trip"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(TravelWishName, "  Kyoto   trip ") == TravelWishName("Kyoto trip")


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(TravelWishName, "   ")
