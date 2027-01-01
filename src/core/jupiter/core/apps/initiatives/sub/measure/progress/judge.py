"""Turning how each checkpoint went into progress."""

from dataclasses import dataclass

from jupiter.core.apps.initiatives.sub.measure.progress.checkpoint_progress import (
    InitiativeCheckpointProgress,
)
from jupiter.core.apps.initiatives.sub.measure.progress.checkpoint_state import (
    InitiativeCheckpointState,
)
from jupiter.core.apps.initiatives.sub.measure.progress.measure_progress import (
    InitiativeMeasureProgress,
)
from jupiter.core.apps.initiatives.sub.measure.progress.resolve_checkpoints import (
    DatedCheckpoint,
)
from jupiter.core.apps.initiatives.sub.measure.progress.state import (
    InitiativeProgressState,
)
from jupiter.framework.base.adate import ADate


@dataclass(frozen=True)
class CheckpointResult:
    """How a checkpoint went, without a state while there is time left for it."""

    state: InitiativeCheckpointState | None = None
    actual: float | None = None
    actual_on: ADate | None = None
    done_cnt: int | None = None
    total_cnt: int | None = None


def describe_checkpoints(
    checkpoints: list[DatedCheckpoint],
    results: list[CheckpointResult],
) -> list[InitiativeCheckpointProgress]:
    """Say how each checkpoint went.

    A result has no state while there is time left. The first of those is the next
    checkpoint, and the others are later.
    """
    described = []
    open_state = InitiativeCheckpointState.NEXT
    for checkpoint, result in zip(checkpoints, results, strict=True):
        described.append(
            InitiativeCheckpointProgress(
                value=checkpoint.value,
                date=checkpoint.date,
                state=result.state or open_state,
                actual=result.actual,
                actual_on=result.actual_on,
                done_cnt=result.done_cnt,
                total_cnt=result.total_cnt,
            )
        )
        if result.state is None:
            open_state = InitiativeCheckpointState.LATER
    return described


def nothing_yet(
    checkpoints: list[DatedCheckpoint], current: float | None = None
) -> InitiativeMeasureProgress:
    """The progress before the start, when there is nothing to judge."""
    return InitiativeMeasureProgress(
        state=InitiativeProgressState.NOT_STARTED,
        percent=0,
        expected_percent=None,
        current=current,
        expected=None,
        checkpoints=describe_checkpoints(
            checkpoints, [CheckpointResult()] * len(checkpoints)
        ),
        start_value=None,
        since=None,
        done_cnt=None,
        total_cnt=None,
        holding_since=None,
        holding_until=None,
    )


def settled_state(
    last: InitiativeCheckpointState,
) -> InitiativeProgressState | None:
    """The state the last checkpoint settles, if it does."""
    match last:
        case InitiativeCheckpointState.REACHED:
            return InitiativeProgressState.REACHED
        case InitiativeCheckpointState.MISSED:
            return InitiativeProgressState.MISSED
        case InitiativeCheckpointState.SKIPPED:
            return InitiativeProgressState.NO_DATA
        case _:
            return None


def on_track_if(is_on_track: bool) -> InitiativeProgressState:
    """On track, or behind."""
    return (
        InitiativeProgressState.ON_TRACK
        if is_on_track
        else InitiativeProgressState.BEHIND
    )
