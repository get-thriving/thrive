"""Tests for how often a habit or a chore is done."""

from jupiter.core.apps.initiatives.sub.measure.progress.due_task import DueTask
from jupiter.core.apps.initiatives.sub.measure.progress.measure_progress import (
    InitiativeMeasureProgress,
)
from jupiter.core.apps.initiatives.sub.measure.progress.share import share_progress
from jupiter.core.apps.initiatives.sub.measure.target.share import InitiativeShareTarget
from jupiter.core.apps.initiatives.testing.measures import (
    a_moment,
    checkpoints,
    how_checkpoints_went,
)
from jupiter.framework.base.adate import ADate

_TARGET = InitiativeShareTarget.new(
    checkpoints((50, "2026-03-01"), (75, "2026-06-01"), (90, "2026-09-01"))
)


def _due(from_day: str, done: int, not_done: int) -> list[DueTask]:
    """Some days in a row, the done ones first."""
    first = ADate.from_str(from_day)
    days = [first.add_days(i) for i in range(done + not_done)]
    return [DueTask(day, day if i < done else None) for i, day in enumerate(days)]


_FIRST = _due("2026-01-05", 5, 5)  # 50%


def _progress(
    today: str, *tasks: list[DueTask], is_finished: bool = False
) -> InitiativeMeasureProgress:
    return share_progress(
        _TARGET,
        a_moment(today, is_finished=is_finished),
        [task for some in tasks for task in some],
    )


def test_each_stretch_is_judged_on_its_own() -> None:
    """A slow first one does not hide getting better."""
    progress = _progress("2026-04-01", _FIRST, _due("2026-03-02", 8, 2))

    assert progress.state.value == "on-track"
    assert (progress.percent, progress.current) == (80, 80)
    assert (progress.expected_percent, progress.expected) == (75, 75)
    assert how_checkpoints_went(progress) == [
        ("reached", 50),
        ("next", None),
        ("later", None),
    ]


def test_less_than_the_checkpoint_is_behind() -> None:
    """And missed when its day has passed, though the next can still be reached."""
    tasks = _due("2026-01-05", 4, 6)

    assert _progress("2026-02-01", tasks).state.value == "behind"
    assert how_checkpoints_went(_progress("2026-03-01", tasks))[0] == ("next", None)
    passed = _progress("2026-03-02", tasks)
    assert how_checkpoints_went(passed)[0] == ("missed", 40)


def test_the_days_of_a_checkpoint_end_with_its_own() -> None:
    """The next one begins on the day after."""
    progress = _progress(
        "2026-03-10", _due("2026-03-01", 1, 0), _due("2026-03-02", 0, 1)
    )

    assert how_checkpoints_went(progress)[0] == ("reached", 100)
    assert progress.current == 0


def test_one_that_is_due_today_is_not_held_against_anyone() -> None:
    """Unless it is done already, and then it counts."""
    today = ADate.from_str("2026-01-15")

    assert _progress("2026-01-15", _FIRST, [DueTask(today, None)]).percent == 50
    assert _progress("2026-01-15", _FIRST, [DueTask(today, today)]).percent == 55


def test_with_nothing_due_it_is_not_started() -> None:
    """Or what was due was before the start."""
    progress = _progress("2026-01-10", _due("2025-12-01", 10, 0))

    assert progress.state.value == "not-started"
    assert (progress.percent, progress.current, progress.expected) == (0, None, 50)
    assert _progress("2025-12-15", _FIRST).state.value == "not-started"
    assert _progress("2025-12-15", _FIRST).expected is None


def test_at_the_beginning_of_a_stretch_the_one_before_is_shown() -> None:
    """By its own percent, as nothing was due yet."""
    progress = _progress("2026-03-02", _FIRST)

    assert (progress.current, progress.expected) == (50, 50)
    assert progress.state.value == "on-track"


def test_a_stretch_with_nothing_due_is_skipped() -> None:
    """A suspended habit was neither done nor missed."""
    progress = _progress("2026-07-01", _FIRST)
    over = _progress("2026-09-02", _FIRST)

    assert how_checkpoints_went(progress)[1] == ("skipped", None)
    assert over.state.value == "no-data"
    assert over.current == 50


def test_the_last_checkpoint_settles_it() -> None:
    """Once its day has passed, and not before."""
    good, bad = _due("2026-06-02", 9, 1), _due("2026-06-02", 8, 2)

    assert _progress("2026-09-01", good).state.value == "on-track"
    assert _progress("2026-09-02", good).state.value == "reached"
    assert _progress("2026-09-02", bad).state.value == "missed"


def test_finishing_early_settles_it() -> None:
    """The stretch it was in by what there was, and the ones to come as missed."""
    progress = _progress(
        "2026-04-01", _FIRST, _due("2026-03-02", 8, 2), is_finished=True
    )

    assert progress.state.value == "missed"
    assert how_checkpoints_went(progress) == [
        ("reached", 50),
        ("reached", 80),
        ("missed", None),
    ]
    assert progress.current == 80


def test_it_says_what_the_percents_are_of() -> None:
    """The current one is of the stretch it is in."""
    progress = _progress("2026-04-01", _FIRST, _due("2026-03-02", 8, 2))

    assert str(progress.since) == "2026-03-02"
    assert (progress.done_cnt, progress.total_cnt) == (8, 10)
    assert [(c.done_cnt, c.total_cnt) for c in progress.checkpoints] == [
        (5, 10),
        (None, None),
        (None, None),
    ]
    empty = _progress("2026-04-01")
    assert (empty.since, empty.done_cnt, empty.total_cnt) == (None, None, None)
