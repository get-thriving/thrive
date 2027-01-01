"""How a metric is getting to where it should."""

from dataclasses import dataclass

from jupiter.core.apps.initiatives.sub.measure.progress.checkpoint_state import (
    InitiativeCheckpointState,
)
from jupiter.core.apps.initiatives.sub.measure.progress.judge import (
    CheckpointResult,
    describe_checkpoints,
    nothing_yet,
    on_track_if,
    settled_state,
)
from jupiter.core.apps.initiatives.sub.measure.progress.line import value_on_line
from jupiter.core.apps.initiatives.sub.measure.progress.measure_progress import (
    InitiativeMeasureProgress,
)
from jupiter.core.apps.initiatives.sub.measure.progress.moment import InitiativeMoment
from jupiter.core.apps.initiatives.sub.measure.progress.resolve_checkpoints import (
    DatedCheckpoint,
    resolve_checkpoints,
)
from jupiter.core.apps.initiatives.sub.measure.progress.state import (
    InitiativeProgressState,
)
from jupiter.core.apps.initiatives.sub.measure.target.metric import (
    InitiativeMetricTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.side import InitiativeTargetSide
from jupiter.framework.base.adate import ADate


@dataclass(frozen=True)
class MetricReading:
    """What a metric was on a day."""

    date: ADate
    value: float


@dataclass(frozen=True)
class _Hold:
    since: ADate | None
    until: ADate | None
    is_done: bool


def metric_progress(
    target: InitiativeMetricTarget,
    moment: InitiativeMoment,
    readings: list[MetricReading],
) -> InitiativeMeasureProgress:
    """Work out the progress of a metric from its readings, in the order of their days.

    It starts from the last reading on or before the start, or else from the first
    one after it.
    """
    side = target.side
    checkpoints = resolve_checkpoints(target.checkpoints, moment.end)
    seen = [r for r in readings if r.date <= moment.day]
    if moment.is_before_the_start:
        return nothing_yet(checkpoints, seen[-1].value if seen else None)

    until_start = [r for r in seen if r.date <= moment.start]
    walk = until_start[-1:] + seen[len(until_start) :]
    last = checkpoints[-1]
    results = [
        _checkpoint_result(
            side,
            moment,
            walk,
            c,
            holds=c is last and target.hold_for_months is not None,
        )
        for c in checkpoints
    ]
    described = describe_checkpoints(checkpoints, results)
    state = settled_state(described[-1].state)
    if not walk:
        return InitiativeMeasureProgress(
            state=state or InitiativeProgressState.NO_DATA,
            percent=0,
            expected_percent=None,
            current=None,
            expected=None,
            checkpoints=described,
            start_value=None,
            since=None,
            done_cnt=None,
            total_cnt=None,
            holding_since=None,
            holding_until=None,
        )

    baseline, latest = walk[0], walk[-1]
    line_start = max(baseline.date, moment.start)
    # A checkpoint the baseline already meets asks for nothing better than it.
    expected = value_on_line(
        [(line_start, baseline.value)]
        + [
            (c.date, side.better_of(baseline.value, c.value))
            for c in checkpoints
            if c.date > line_start
        ],
        moment.day,
    )
    hold = _Hold(None, None, False)
    if state is None:
        following = next(
            c
            for c, result in zip(checkpoints, results, strict=True)
            if result.state is None
        )
        state = on_track_if(
            side.is_met(latest.value, following.value)
            or side.is_met(latest.value, expected)
        )
    elif (
        state is InitiativeProgressState.REACHED and target.hold_for_months is not None
    ):
        hold = _hold(side, moment, walk, last.value, target.hold_for_months)
        if not hold.is_done:
            if moment.is_settled:
                state = InitiativeProgressState.MISSED
            elif hold.until is not None and hold.until <= moment.end:
                state = InitiativeProgressState.HOLDING
            else:
                # It was lost, maybe too late to begin again before the end.
                state = InitiativeProgressState.BEHIND

    return InitiativeMeasureProgress(
        state=state,
        percent=_percent_of_the_way(side, baseline.value, latest.value, last.value),
        expected_percent=_percent_of_the_way(
            side, baseline.value, expected, last.value
        ),
        current=latest.value,
        expected=expected,
        checkpoints=described,
        start_value=baseline.value,
        since=None,
        done_cnt=None,
        total_cnt=None,
        holding_since=hold.since,
        holding_until=hold.until,
    )


def _checkpoint_result(
    side: InitiativeTargetSide,
    moment: InitiativeMoment,
    walk: list[MetricReading],
    checkpoint: DatedCheckpoint,
    holds: bool,
) -> CheckpointResult:
    in_time = [r for r in walk if r.date <= checkpoint.date]
    is_over = moment.is_settled or moment.has_passed(checkpoint.date)
    last = in_time[-1] if is_over and in_time else None

    # One that was met from the start only asks to stay there. When the value is to
    # be held, staying there is what the hold asks for.
    if in_time and not holds and side.is_met(walk[0].value, checkpoint.value):
        if not is_over:
            return CheckpointResult()
        return _what_there_was(
            (
                InitiativeCheckpointState.REACHED
                if side.is_met(in_time[-1].value, checkpoint.value)
                else InitiativeCheckpointState.MISSED
            ),
            last,
        )

    for reading in in_time:
        if side.is_met(reading.value, checkpoint.value):
            return _what_there_was(InitiativeCheckpointState.REACHED, reading)
    return _what_there_was(InitiativeCheckpointState.MISSED if is_over else None, last)


def _what_there_was(
    state: InitiativeCheckpointState | None, reading: MetricReading | None
) -> CheckpointResult:
    return CheckpointResult(
        state,
        reading.value if reading is not None else None,
        reading.date if reading is not None else None,
    )


def _hold(
    side: InitiativeTargetSide,
    moment: InitiativeMoment,
    walk: list[MetricReading],
    value: float,
    months: int,
) -> _Hold:
    """Find the stretch a value is held for, which begins again when it is lost."""
    since: ADate | None = None
    for reading in walk:
        if not side.is_met(reading.value, value):
            since = None
        elif since is None:
            since = max(reading.date, moment.start)
        elif reading.date >= since.add_months(months):
            return _Hold(since, since.add_months(months), True)
    return _Hold(since, since.add_months(months) if since else None, False)


def _percent_of_the_way(
    side: InitiativeTargetSide, baseline: float, value: float, wanted: float
) -> float:
    if side.is_met(baseline, wanted):
        # There is no way to go, only a place to stay in.
        return 100 if side.is_met(value, wanted) else 0
    return max(0.0, min(100.0, 100 * (value - baseline) / (wanted - baseline)))
