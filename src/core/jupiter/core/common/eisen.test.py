"""Tests for the Eisenhower status of a task."""

import pytest
from jupiter.core.common.eisen import Eisen
from jupiter.core.testing.codecs import stored_and_read_back


def test_is_ordered_from_most_pressing() -> None:
    """Important and urgent sorts first, regular last."""
    assert sorted([Eisen.REGULAR, Eisen.URGENT, Eisen.IMPORTANT_AND_URGENT]) == [
        Eisen.IMPORTANT_AND_URGENT,
        Eisen.URGENT,
        Eisen.REGULAR,
    ]
    assert Eisen.IMPORTANT < Eisen.URGENT
    assert Eisen.REGULAR >= Eisen.REGULAR


def test_does_not_compare_with_something_else() -> None:
    """A status is only ordered among statuses."""
    with pytest.raises(Exception, match="Cannot compare an Eisenhower status"):
        assert Eisen.REGULAR < "regular"


@pytest.mark.parametrize("eisen", list(Eisen))
def test_goes_to_the_database_and_back(eisen: Eisen) -> None:
    """Each status is read back as itself."""
    assert stored_and_read_back(eisen) is eisen
