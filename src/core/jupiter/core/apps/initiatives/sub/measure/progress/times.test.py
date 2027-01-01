"""Tests for how many times a habit or a chore was done."""

from jupiter.core.apps.initiatives.sub.measure.progress.due_task import DueTask
from jupiter.core.apps.initiatives.sub.measure.progress.measure_progress import (
    InitiativeMeasureProgress,
)
from jupiter.core.apps.initiatives.sub.measure.progress.times import times_progress
from jupiter.core.apps.initiatives.sub.measure.target.times import InitiativeTimesTarget
from jupiter.core.apps.initiatives.testing.measures import (
    a_moment,
    checkpoints,
    how_checkpoints_went,
)
from jupiter.framework.base.adate import ADate

_TARGET = InitiativeTimesTarget.new(checkpoints((10, "2026-04-11"), (30, None)))


def _due(from_day: str, done: int, not_done: int = 0) -> list[DueTask]:
    first = ADate.from_str(from_day)
    days = [first.add_days(i) for i in range(done + not_done)]
    return [DueTask(day, day if i < done else None) for i, day in enumerate(days)]


def _progress(
    today: str, *tasks: list[DueTask], is_finished: bool = False
) -> InitiativeMeasureProgress:
    return times_progress(
        _TARGET,
        a_moment(today, is_finished=is_finished),
        [task for some in tasks for task in some],
    )


def test_it_is_on_track_by_the_line_from_nothing() -> None:
    """Half way to ten there should be five of them."""
    five, four = _due("2026-01-05", 5, 3), _due("2026-01-05", 4, 3)
    progress = _progress("2026-02-20", five)

    assert progress.state.value == "on-track"
    assert (progress.current, progress.expected) == (5, 5)
    assert progress.percent == progress.expected_percent == 100 * 5 / 30
    assert how_checkpoints_went(progress) == [("next", None), ("later", None)]
    assert _progress("2026-02-20", four).state.value == "behind"
    # A day earlier it is 4.95 of them, which is four whole ones.
    assert _progress("2026-02-19", four).state.value == "on-track"


def test_times_add_up_across_checkpoints() -> None:
    """Missing one leaves as much to do for the next."""
    progress = _progress("2026-05-01", _due("2026-02-01", 8), _due("2026-04-12", 6))

    assert how_checkpoints_went(progress) == [("missed", 8), ("next", None)]
    assert progress.current == 14
    assert progress.state.value == "on-track"


def test_it_can_be_reached_early() -> None:
    """And it does not go over the whole of the bar."""
    progress = _progress("2026-03-01", _due("2026-01-05", 33))

    assert progress.state.value == "reached"
    assert (progress.current, progress.percent) == (33, 100)
    assert how_checkpoints_went(progress) == [("reached", 33), ("reached", 33)]


def test_what_was_due_or_done_in_time_counts() -> None:
    """Marking it a day late is fine, and so is doing it ahead."""
    day = ADate.from_str
    marked_late = DueTask(day("2026-04-11"), day("2026-04-13"))
    done_ahead = DueTask(day("2026-04-30"), day("2026-04-10"))
    neither = DueTask(day("2026-04-12"), day("2026-04-12"))

    progress = _progress("2026-05-01", [marked_late, done_ahead, neither])
    assert how_checkpoints_went(progress)[0] == ("missed", 2)
    assert progress.current == 3


def test_with_nothing_due_it_is_not_started() -> None:
    """Or only before the start."""
    progress = _progress("2026-03-01", _due("2025-12-20", 5))

    assert progress.state.value == "not-started"
    assert (progress.percent, progress.current) == (0, 0)
    assert _progress("2025-12-25", _due("2025-12-20", 5)).expected is None


def test_it_is_missed_at_the_end() -> None:
    """Or when finished early."""
    tasks = _due("2026-02-01", 12)

    assert _progress("2026-12-31", tasks).state.value == "behind"
    assert _progress("2027-01-01", tasks).state.value == "missed"
    finished = _progress("2026-03-01", tasks, is_finished=True)
    assert finished.state.value == "missed"
    assert how_checkpoints_went(finished) == [("reached", 12), ("missed", 12)]
