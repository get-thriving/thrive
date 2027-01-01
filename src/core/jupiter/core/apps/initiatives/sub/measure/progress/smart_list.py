"""How much of a smart list is done."""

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
from jupiter.core.apps.initiatives.sub.measure.progress.percent import percent_of
from jupiter.core.apps.initiatives.sub.measure.progress.resolve_checkpoints import (
    DatedCheckpoint,
    resolve_checkpoints,
)
from jupiter.core.apps.initiatives.sub.measure.progress.state import (
    InitiativeProgressState,
)
from jupiter.core.apps.initiatives.sub.measure.target.smart_list import (
    InitiativeSmartListTarget,
)
from jupiter.framework.base.adate import ADate


@dataclass(frozen=True)
class SmartListEntry:
    """When an item got on a list, and when it was done, if it was."""

    added_on: ADate
    done_on: ADate | None


def smart_list_progress(
    target: InitiativeSmartListTarget,
    moment: InitiativeMoment,
    entries: list[SmartListEntry],
) -> InitiativeMeasureProgress:
    """Work out how much of a list is done, out of what was on it at the time."""
    checkpoints = resolve_checkpoints(target.checkpoints, moment.end)
    counts = _done_out_of(entries, moment.day)
    current = percent_of(*counts) if counts else None
    if moment.is_before_the_start:
        return nothing_yet(checkpoints, current)

    described = describe_checkpoints(
        checkpoints, [_checkpoint_result(moment, entries, c) for c in checkpoints]
    )
    expected = value_on_line(
        [(moment.start, 0.0)] + [(c.date, c.value) for c in checkpoints], moment.day
    )
    return InitiativeMeasureProgress(
        state=settled_state(described[-1].state)
        or (
            InitiativeProgressState.NOT_STARTED
            if current is None
            else on_track_if(current >= expected)
        ),
        percent=current or 0,
        expected_percent=expected,
        current=current,
        expected=expected,
        checkpoints=described,
        start_value=None,
        since=None,
        done_cnt=counts[0] if counts else None,
        total_cnt=counts[1] if counts else None,
        holding_since=None,
        holding_until=None,
    )


def _checkpoint_result(
    moment: InitiativeMoment, entries: list[SmartListEntry], checkpoint: DatedCheckpoint
) -> CheckpointResult:
    counts = _done_out_of(entries, min(checkpoint.date, moment.day))
    done = percent_of(*counts) if counts else None
    if done is not None and done >= checkpoint.value:
        return CheckpointResult(InitiativeCheckpointState.REACHED, done)
    if moment.is_settled or moment.has_passed(checkpoint.date):
        return CheckpointResult(InitiativeCheckpointState.MISSED, done)
    return CheckpointResult()


def _done_out_of(entries: list[SmartListEntry], day: ADate) -> tuple[int, int] | None:
    """The items done by a day, and all there were, if there were any."""
    there = [e for e in entries if e.added_on <= day]
    if not there:
        return None
    return (
        sum(1 for e in there if e.done_on is not None and e.done_on <= day),
        len(there),
    )
