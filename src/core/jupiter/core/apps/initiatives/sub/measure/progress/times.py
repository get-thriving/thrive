"""How many times a habit or a chore was done."""

import math

from jupiter.core.apps.initiatives.sub.measure.progress.checkpoint_state import (
    InitiativeCheckpointState,
)
from jupiter.core.apps.initiatives.sub.measure.progress.due_task import DueTask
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
from jupiter.core.apps.initiatives.sub.measure.target.times import InitiativeTimesTarget
from jupiter.framework.base.adate import ADate


def times_progress(
    target: InitiativeTimesTarget, moment: InitiativeMoment, tasks: list[DueTask]
) -> InitiativeMeasureProgress:
    """Count the times something was done since the start, across the checkpoints."""
    checkpoints = resolve_checkpoints(target.checkpoints, moment.end)
    if moment.is_before_the_start:
        return nothing_yet(checkpoints)

    counted = [t for t in tasks if t.due_on >= moment.start]
    described = describe_checkpoints(
        checkpoints, [_checkpoint_result(moment, counted, c) for c in checkpoints]
    )
    current = _times_done(counted, moment.day)
    # Nobody does a thing half a time.
    expected = math.floor(
        value_on_line(
            [(moment.start, 0.0)] + [(c.date, c.value) for c in checkpoints], moment.day
        )
    )
    wanted = checkpoints[-1].value
    return InitiativeMeasureProgress(
        state=settled_state(described[-1].state)
        or (
            on_track_if(current >= expected)
            if any(t.is_to_judge(moment.open_day) for t in counted)
            else InitiativeProgressState.NOT_STARTED
        ),
        percent=min(100.0, 100 * current / wanted),
        expected_percent=100 * expected / wanted,
        current=current,
        expected=expected,
        checkpoints=described,
        start_value=None,
        since=None,
        done_cnt=None,
        total_cnt=None,
        holding_since=None,
        holding_until=None,
    )


def _checkpoint_result(
    moment: InitiativeMoment, tasks: list[DueTask], checkpoint: DatedCheckpoint
) -> CheckpointResult:
    times = _times_done(tasks, min(checkpoint.date, moment.day))
    if times >= checkpoint.value:
        return CheckpointResult(InitiativeCheckpointState.REACHED, times)
    if moment.is_settled or moment.has_passed(checkpoint.date):
        return CheckpointResult(InitiativeCheckpointState.MISSED, times)
    return CheckpointResult()


def _times_done(tasks: list[DueTask], day: ADate) -> int:
    """The times done by a day.

    One that was due by then counts though it was only marked later, and so does one
    that was done by then though it was due later.
    """
    return sum(
        1 for t in tasks if t.done_on is not None and min(t.due_on, t.done_on) <= day
    )
