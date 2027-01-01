"""Tests for how much of a smart list is done."""

import pytest
from jupiter.core.apps.initiatives.sub.measure.progress.measure_progress import (
    InitiativeMeasureProgress,
)
from jupiter.core.apps.initiatives.sub.measure.progress.smart_list import (
    SmartListEntry,
    smart_list_progress,
)
from jupiter.core.apps.initiatives.sub.measure.target.smart_list import (
    InitiativeSmartListTarget,
)
from jupiter.core.apps.initiatives.testing.measures import (
    a_moment,
    checkpoints,
    how_checkpoints_went,
)
from jupiter.framework.base.adate import ADate

_TARGET = InitiativeSmartListTarget.new(checkpoints((50, "2026-07-02"), (100, None)))
_OLD = "2025-01-01"


def _progress(
    today: str, *items: tuple[str, str | None], is_finished: bool = False
) -> InitiativeMeasureProgress:
    return smart_list_progress(
        _TARGET,
        a_moment(today, is_finished=is_finished),
        [
            SmartListEntry(
                ADate.from_str(added), ADate.from_str(done) if done else None
            )
            for added, done in items
        ],
    )


def test_it_is_on_track_by_the_line_from_nothing() -> None:
    """A quarter of the list half way to having half of it."""
    todo = (_OLD, None)
    progress = _progress("2026-04-02", todo, todo, todo, (_OLD, "2026-02-01"))

    assert progress.state.value == "on-track"
    assert (progress.percent, progress.current) == (25, 25)
    assert progress.expected == pytest.approx(25)
    assert progress.expected_percent == progress.expected
    assert how_checkpoints_went(progress) == [("next", None), ("later", None)]
    assert _progress("2026-04-02", todo, todo).state.value == "behind"


def test_a_checkpoint_is_about_the_list_at_the_time() -> None:
    """What was added or done later does not change how it went."""
    progress = _progress(
        "2026-08-01",
        (_OLD, "2026-06-01"),
        (_OLD, "2026-07-20"),
        ("2026-07-10", None),
        ("2026-07-10", None),
    )

    assert how_checkpoints_went(progress) == [("reached", 50), ("next", None)]
    assert progress.current == 50
    late = _progress("2026-08-01", (_OLD, None), (_OLD, "2026-07-20"))
    assert how_checkpoints_went(late)[0] == ("missed", 0)


def test_it_can_be_reached_early() -> None:
    """And no longer, if there is more on the list before its day."""
    done = (_OLD, "2026-02-01")

    assert _progress("2026-03-01", done).state.value == "reached"
    more = _progress("2026-03-01", done, ("2026-02-15", None))
    assert more.state.value == "on-track"
    assert how_checkpoints_went(more) == [("reached", 50), ("next", None)]


def test_an_empty_list_is_not_started() -> None:
    """Until it is too late for it."""
    progress = _progress("2026-08-01")

    assert progress.state.value == "not-started"
    assert (progress.percent, progress.current) == (0, None)
    assert how_checkpoints_went(progress) == [("missed", None), ("next", None)]
    assert _progress("2027-02-01").state.value == "missed"


def test_before_the_start_it_is_not_started() -> None:
    """With what is done so far."""
    progress = _progress("2025-12-01", (_OLD, _OLD))

    assert (progress.state.value, progress.current) == ("not-started", 100)


def test_finishing_early_settles_it() -> None:
    """What was not reached by then is missed."""
    progress = _progress(
        "2026-04-01", (_OLD, "2026-02-01"), (_OLD, None), is_finished=True
    )

    assert progress.state.value == "missed"
    assert how_checkpoints_went(progress) == [("reached", 50), ("missed", 50)]


def test_it_says_how_many_items_there_are() -> None:
    """Unless there are none."""
    some = _progress("2026-04-02", (_OLD, None), (_OLD, "2026-02-01"))
    none = _progress("2026-04-02")

    assert (some.done_cnt, some.total_cnt) == (1, 2)
    assert (none.done_cnt, none.total_cnt) == (None, None)
