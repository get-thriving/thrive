"""Tests for the color of a schedule stream."""

import pytest
from jupiter.core.apps.schedule.sub.stream.color import ScheduleStreamColor
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.realm.realm import RealmDecodingError


@pytest.mark.parametrize("color", list(ScheduleStreamColor))
def test_every_color_is_stored_and_read_back(color: ScheduleStreamColor) -> None:
    """By its name."""
    assert stored_and_read_back(color) == color


def test_a_color_is_read_from_its_name() -> None:
    """In lower case."""
    assert read(ScheduleStreamColor, "magenta") == ScheduleStreamColor.MAGENTA


def test_an_unknown_color_is_refused() -> None:
    """There are ten to choose from."""
    with pytest.raises(RealmDecodingError):
        read(ScheduleStreamColor, "teal")
