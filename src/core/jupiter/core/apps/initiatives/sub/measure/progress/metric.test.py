"""Tests for how a metric is getting to where it should."""

import pytest
from jupiter.core.apps.initiatives.sub.measure.progress.measure_progress import (
    InitiativeMeasureProgress,
)
from jupiter.core.apps.initiatives.sub.measure.progress.metric import (
    MetricReading,
    metric_progress,
)
from jupiter.core.apps.initiatives.sub.measure.target.metric import (
    InitiativeMetricTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.side import InitiativeTargetSide
from jupiter.core.apps.initiatives.testing.measures import (
    a_moment,
    checkpoints,
    how_checkpoints_went,
)
from jupiter.framework.base.adate import ADate

_AT_MOST = InitiativeTargetSide.AT_MOST
_WEIGHT = InitiativeMetricTarget.new(
    _AT_MOST, checkpoints((90, "2026-03-01"), (87, "2026-06-01"), (85, "2026-09-01"))
)
_HELD = InitiativeMetricTarget.new(
    _AT_MOST, checkpoints((90, "2026-03-01"), (85, "2026-06-01")), hold_for_months=3
)


def _progress(
    today: str,
    *readings: tuple[str, float],
    target: InitiativeMetricTarget = _WEIGHT,
    is_finished: bool = False,
) -> InitiativeMeasureProgress:
    return metric_progress(
        target,
        a_moment(today, is_finished=is_finished),
        [MetricReading(ADate.from_str(day), value) for day, value in readings],
    )


def test_it_is_on_track_by_the_line_to_the_next_checkpoint() -> None:
    """From 94 at the start to 90 on 1 March it should be just under 92 by now."""
    on_track = _progress("2026-01-31", ("2025-12-20", 94), ("2026-01-30", 91.9))
    behind = _progress("2026-01-31", ("2025-12-20", 94), ("2026-01-30", 92))

    assert on_track.state.value == "on-track"
    assert behind.state.value == "behind"
    assert on_track.current == 91.9
    assert on_track.expected == pytest.approx(94 - 4 * 30 / 59)
    assert on_track.percent == pytest.approx(100 * 2.1 / 9)
    assert on_track.expected_percent == pytest.approx(100 * (4 * 30 / 59) / 9)
    assert how_checkpoints_went(on_track) == [
        ("next", None),
        ("later", None),
        ("later", None),
    ]


def test_having_the_next_value_already_is_on_track() -> None:
    """Even one that is not yet on the line past it."""
    progress = _progress("2026-05-31", ("2026-01-01", 94), ("2026-05-30", 88.9))
    ahead = _progress("2026-02-01", ("2026-01-01", 94), ("2026-01-31", 89))

    assert progress.state.value == "behind"
    assert ahead.state.value == "on-track"
    assert how_checkpoints_went(ahead)[:2] == [("reached", 89), ("next", None)]


def test_a_checkpoint_is_reached_by_its_day() -> None:
    """Or it is missed, which the next one can make up for."""
    readings = [("2026-01-01", 94.0), ("2026-03-01", 90.0), ("2026-06-02", 86.9)]

    assert how_checkpoints_went(_progress("2026-06-03", *readings)) == [
        ("reached", 90),
        ("missed", 90),
        ("next", None),
    ]
    assert _progress("2026-06-03", *readings).state.value == "on-track"


def test_a_checkpoint_has_until_the_end_of_its_day() -> None:
    """It is missed from the next."""
    readings = [("2026-01-01", 94.0), ("2026-02-20", 91.0)]

    assert how_checkpoints_went(_progress("2026-03-01", *readings))[0] == ("next", None)
    assert how_checkpoints_went(_progress("2026-03-02", *readings))[0] == ("missed", 91)


def test_the_last_checkpoint_settles_it() -> None:
    """Once reached it stays so, and missed it is missed."""
    down = ("2026-01-01", 94.0)
    reached = _progress("2026-12-01", down, ("2026-08-20", 84.5), ("2026-11-01", 88))
    missed = _progress("2026-09-02", down, ("2026-08-20", 86), ("2026-09-02", 85))

    assert reached.state.value == "reached"
    assert reached.percent == pytest.approx(100 * 6 / 9)
    assert reached.holding_since is None
    assert missed.state.value == "missed"
    assert how_checkpoints_went(missed)[2] == ("missed", 86)


def test_it_starts_from_the_last_reading_before_the_start() -> None:
    """Older ones are left out, and without one it starts from the first after."""
    before = _progress("2026-02-01", ("2025-06-01", 84), ("2025-12-31", 94))
    after = _progress("2026-02-10", ("2026-02-01", 94), ("2026-02-09", 92))

    assert before.state.value == "behind"
    assert before.percent == 0
    assert after.expected == pytest.approx(94 - 4 * 9 / 28)
    assert after.state.value == "on-track"


def test_readings_in_the_future_are_not_looked_at() -> None:
    """Somebody can enter one for next week."""
    assert _progress("2026-01-10", ("2026-01-05", 94), ("2026-01-17", 80)).current == 94


def test_without_readings_there_is_no_data() -> None:
    """Until it is too late for any."""
    progress = _progress("2026-04-01")

    assert progress.state.value == "no-data"
    assert (progress.percent, progress.current, progress.expected) == (0, None, None)
    assert how_checkpoints_went(progress)[:2] == [("missed", None), ("next", None)]
    assert _progress("2026-09-02").state.value == "missed"


def test_before_the_start_it_is_not_started() -> None:
    """With what it is at, if anything."""
    progress = _progress("2025-12-15", ("2025-12-14", 84))

    assert (progress.state.value, progress.current) == ("not-started", 84)
    assert _progress("2025-12-15").current is None


def test_finishing_early_settles_it() -> None:
    """What was not reached by then is missed."""
    progress = _progress(
        "2026-04-01", ("2026-01-01", 94), ("2026-02-20", 88), is_finished=True
    )

    assert progress.state.value == "missed"
    assert how_checkpoints_went(progress) == [
        ("reached", 88),
        ("missed", 88),
        ("missed", 88),
    ]


def test_going_up_is_the_same_the_other_way() -> None:
    """For a metric that should be at least something."""
    savings = InitiativeMetricTarget.new(
        InitiativeTargetSide.AT_LEAST, checkpoints((1000, None))
    )
    progress = _progress(
        "2026-07-02", ("2026-01-01", 0), ("2026-07-01", 510), target=savings
    )

    assert progress.state.value == "on-track"
    assert progress.percent == 51
    assert progress.expected == pytest.approx(500)


def test_a_value_it_had_from_the_start_is_to_stay() -> None:
    """It is judged on the day, as there is nothing to reach."""
    stay = InitiativeMetricTarget.new(
        _AT_MOST, checkpoints((85, "2026-03-01"), (85, "2026-06-01"))
    )
    good = [("2026-01-01", 84.0), ("2026-02-20", 84.5)]
    slip = ("2026-03-10", 86.0)

    progress = _progress("2026-02-21", *good, target=stay)
    assert progress.state.value == "on-track"
    assert (progress.percent, progress.expected_percent) == (100, 100)
    assert how_checkpoints_went(progress) == [("next", None), ("later", None)]

    slipped = _progress("2026-03-11", *good, slip, target=stay)
    assert slipped.state.value == "behind"
    assert slipped.percent == 0
    assert how_checkpoints_went(slipped) == [("reached", 84.5), ("next", None)]

    assert _progress("2026-06-02", *good, slip, target=stay).state.value == "missed"
    assert _progress("2026-06-02", *good, target=stay).state.value == "reached"


def test_a_value_is_held_once_it_is_reached() -> None:
    """For three months, which a reading after them shows."""
    way = [("2026-01-01", 94.0), ("2026-02-20", 89.0), ("2026-05-20", 85.0)]

    holding = _progress("2026-07-01", *way, target=_HELD)
    assert holding.state.value == "holding"
    assert holding.holding_since == ADate.from_str("2026-05-20")
    assert holding.holding_until == ADate.from_str("2026-08-20")
    assert how_checkpoints_went(holding) == [("reached", 89), ("reached", 85)]

    # The months have passed, but nobody looked.
    assert _progress("2026-09-01", *way, target=_HELD).state.value == "holding"
    held = _progress("2026-09-01", *way, ("2026-08-20", 84), target=_HELD)
    assert held.state.value == "reached"
    # Once held it is done with.
    after = [("2026-08-20", 84.0), ("2026-10-01", 90.0)]
    assert _progress("2026-10-02", *way, *after, target=_HELD).state.value == "reached"


def test_a_lost_value_is_held_from_the_beginning_again() -> None:
    """Until then it is behind, and at the end it is missed."""
    way = [("2026-01-01", 94.0), ("2026-05-20", 85.0), ("2026-07-01", 86.0)]

    lost = _progress("2026-07-02", *way, target=_HELD)
    assert lost.state.value == "behind"
    assert (lost.holding_since, lost.holding_until) == (None, None)

    again = _progress("2026-07-20", *way, ("2026-07-15", 85), target=_HELD)
    assert again.state.value == "holding"
    assert again.holding_since == ADate.from_str("2026-07-15")

    # There are no three months left.
    late = _progress("2026-11-20", *way, ("2026-11-15", 85), target=_HELD)
    assert late.state.value == "behind"
    over = _progress("2027-01-10", *way, ("2026-11-15", 85), target=_HELD)
    assert over.state.value == "missed"


def test_a_value_to_hold_is_to_be_reached_first() -> None:
    """By its day."""
    progress = _progress("2026-06-02", ("2026-01-01", 94), target=_HELD)

    assert progress.state.value == "missed"
    assert progress.holding_since is None


def test_one_that_was_there_before_is_held_from_the_start() -> None:
    """The time before the initiative is not part of it."""
    progress = _progress(
        "2026-02-01", ("2025-06-01", 84), ("2026-01-31", 84), target=_HELD
    )

    assert progress.state.value == "holding"
    assert progress.holding_since == ADate.from_str("2026-01-01")
    assert progress.holding_until == ADate.from_str("2026-04-01")


def test_it_says_where_it_began_and_when_each_checkpoint_was_met() -> None:
    """Or what there was on the last day there was anything, for one missed."""
    progress = _progress(
        "2026-06-10", ("2025-12-20", 94), ("2026-02-22", 90), ("2026-05-30", 88)
    )

    assert progress.start_value == 94
    assert [
        str(c.actual_on) if c.actual_on else None for c in progress.checkpoints
    ] == ["2026-02-22", "2026-05-30", None]
