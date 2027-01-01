"""Tests for how a big plan is getting done."""

from typing import Any

import pytest
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.initiatives.sub.measure.progress.big_plan import (
    BigPlanStanding,
    big_plan_progress,
)
from jupiter.core.apps.initiatives.sub.measure.target.big_plan import (
    InitiativeBigPlanTarget,
)
from jupiter.core.apps.initiatives.testing.measures import a_moment
from jupiter.framework.base.adate import ADate

_JUNE = ADate.from_str("2026-06-01")
_BY_JUNE = InitiativeBigPlanTarget.new(_JUNE)


def _standing(status: BigPlanStatus, **facts: Any) -> BigPlanStanding:
    fields: dict[str, Any] = {
        "done_on": None,
        "due_on": None,
        "tasks_cnt": 4,
        "done_tasks_cnt": 0,
    }
    return BigPlanStanding(status=status, **{**fields, **facts})


_GOING = _standing(BigPlanStatus.IN_PROGRESS, done_tasks_cnt=1)


@pytest.mark.parametrize(
    ("today", "standing", "state"),
    [
        ("2025-12-01", _GOING, "not-started"),  # the initiative is not
        ("2026-03-01", _standing(BigPlanStatus.NOT_STARTED), "not-started"),
        (
            "2026-03-01",
            _standing(BigPlanStatus.NOT_STARTED, done_tasks_cnt=1),
            "on-track",
        ),
        ("2026-03-01", _GOING, "on-track"),
        ("2026-06-01", _GOING, "on-track"),
        ("2026-06-02", _GOING, "missed"),
        ("2026-03-01", _standing(BigPlanStatus.NOT_DONE), "missed"),
    ],
)
def test_it_goes_by_its_status(
    today: str, standing: BigPlanStanding, state: str
) -> None:
    """And by the day to have it done by."""
    progress = big_plan_progress(_BY_JUNE, a_moment(today), standing)

    assert progress.state.value == state


def test_it_is_behind_past_its_own_due_date() -> None:
    """Which can be before the one of the initiative."""
    standing = _standing(BigPlanStatus.IN_PROGRESS, due_on=ADate.from_str("2026-02-28"))

    def state(today: str) -> str:
        return str(big_plan_progress(_BY_JUNE, a_moment(today), standing).state.value)

    assert state("2026-02-28") == "on-track"
    assert state("2026-03-01") == "behind"


def test_done_by_the_day_it_is_reached() -> None:
    """And done later it is missed, though all of it is done."""
    moment = a_moment("2026-07-01")
    in_time = _standing(BigPlanStatus.DONE, done_on=_JUNE, done_tasks_cnt=3)
    late = _standing(BigPlanStatus.DONE, done_on=_JUNE.next_day())

    reached = big_plan_progress(_BY_JUNE, moment, in_time)
    missed = big_plan_progress(_BY_JUNE, moment, late)
    by_the_end = big_plan_progress(InitiativeBigPlanTarget.new(None), moment, late)

    assert (reached.state.value, reached.percent) == ("reached", 100)
    assert (missed.state.value, missed.percent) == ("missed", 100)
    assert by_the_end.state.value == "reached"


def test_its_percent_is_of_its_tasks() -> None:
    """It has no tick and no checkpoints."""
    moment = a_moment("2026-03-01")
    progress = big_plan_progress(_BY_JUNE, moment, _GOING)
    without_tasks = big_plan_progress(
        _BY_JUNE, moment, _standing(BigPlanStatus.IN_PROGRESS, tasks_cnt=0)
    )

    assert (progress.percent, progress.expected_percent) == (25, None)
    assert progress.checkpoints == []
    assert without_tasks.percent == 0


def test_finishing_the_initiative_early_settles_it() -> None:
    """There is no more time for it."""
    progress = big_plan_progress(
        _BY_JUNE, a_moment("2026-03-01", is_finished=True), _GOING
    )

    assert progress.state.value == "missed"


def test_it_says_how_many_of_its_tasks_are_done() -> None:
    """Unless it has none."""
    moment = a_moment("2026-03-01")
    some = big_plan_progress(_BY_JUNE, moment, _GOING)
    none = big_plan_progress(
        _BY_JUNE, moment, _standing(BigPlanStatus.IN_PROGRESS, tasks_cnt=0)
    )

    assert (some.done_cnt, some.total_cnt) == (1, 4)
    assert (none.done_cnt, none.total_cnt) == (None, None)
