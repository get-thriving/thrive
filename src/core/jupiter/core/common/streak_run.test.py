"""Tests for the runs of days on which something was done."""

from collections.abc import Callable

from jupiter.core.common.streak_run import StreakRun
from jupiter.core.testing.codecs import stored, stored_and_read_back
from jupiter.framework.base.adate import ADate


def _june(day: int) -> ADate:
    return ADate.from_components(2026, 6, day)


def _run(days: int, start: int, end: int) -> StreakRun:
    return StreakRun(days=days, start_date=_june(start), end_date=_june(end))


def _paused(*days: int) -> Callable[[ADate], bool]:
    return lambda date: date in {_june(day) for day in days}


def test_no_days_make_no_runs() -> None:
    """And there is no best one."""
    assert StreakRun.find_all([], _paused()) == []
    assert StreakRun.find_best([]) is None


def test_a_missed_day_starts_another_run() -> None:
    """The days can come in any order, and more than once."""
    days = [_june(day) for day in (7, 2, 1, 3, 6, 2)]

    assert StreakRun.find_all(days, _paused()) == [_run(3, 1, 3), _run(2, 6, 7)]


def test_paused_days_are_bridged_but_not_counted() -> None:
    """One missed day among them is enough to end it."""
    days = [_june(1), _june(4), _june(8)]

    assert StreakRun.find_all(days, _paused(2, 3, 5, 7)) == [
        _run(2, 1, 4),
        _run(1, 8, 8),
    ]


def test_a_paused_day_on_which_something_was_done_counts() -> None:
    """A vacation does not stop anyone."""
    days = [_june(1), _june(2), _june(3)]

    assert StreakRun.find_all(days, _paused(2)) == [_run(3, 1, 3)]


def test_the_best_is_the_first_of_the_longest() -> None:
    """Matching it later does not move it."""
    runs = [_run(1, 1, 1), _run(3, 3, 5), _run(3, 7, 9)]

    assert StreakRun.find_best(runs) == _run(3, 3, 5)


def test_is_broken_only_by_a_day_missed_before_the_date() -> None:
    """The date itself is not over yet."""
    run = _run(2, 1, 2)

    assert not run.is_broken_before(_june(2), _paused())
    assert not run.is_broken_before(_june(3), _paused())
    assert run.is_broken_before(_june(4), _paused())
    assert not run.is_broken_before(_june(4), _paused(3))


def test_is_stored_and_read_back() -> None:
    """With its dates as text."""
    run = _run(2, 1, 4)

    assert stored(run) is not None
    assert stored_and_read_back(run) == run
