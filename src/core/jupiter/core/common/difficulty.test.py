"""Tests for the difficulty of a task."""

import pytest
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.testing.codecs import stored_and_read_back


@pytest.mark.parametrize(
    ("difficulty", "minutes"),
    [(Difficulty.EASY, 15), (Difficulty.MEDIUM, 30), (Difficulty.HARD, 60)],
)
def test_a_harder_task_is_given_more_time(difficulty: Difficulty, minutes: int) -> None:
    """The length of the event a task gets on the calendar."""
    assert difficulty.default_event_duration_mins == minutes


def test_is_ordered_from_hardest() -> None:
    """Hard sorts first."""
    assert sorted([Difficulty.EASY, Difficulty.HARD, Difficulty.MEDIUM]) == [
        Difficulty.HARD,
        Difficulty.MEDIUM,
        Difficulty.EASY,
    ]


def test_does_not_compare_with_something_else() -> None:
    """A difficulty is only ordered among difficulties."""
    with pytest.raises(Exception, match="Cannot compare a difficulty"):
        assert Difficulty.EASY < 1


@pytest.mark.parametrize("difficulty", list(Difficulty))
def test_goes_to_the_database_and_back(difficulty: Difficulty) -> None:
    """Each difficulty is read back as itself."""
    assert stored_and_read_back(difficulty) is difficulty
