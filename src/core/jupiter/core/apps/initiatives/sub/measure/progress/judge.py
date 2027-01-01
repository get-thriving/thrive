"""Turning how each checkpoint went into progress."""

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


def describe_checkpoints(
    checkpoints: list[DatedCheckpoint],
    results: list[tuple[InitiativeCheckpointState | None, float | None]],
) -> list[InitiativeCheckpointProgress]:
    """Say how each checkpoint went.

    A result has no state while there is time left. The first of those is the next
    checkpoint, and the others are later.
    """
    described = []
    open_state = InitiativeCheckpointState.NEXT
    for checkpoint, (state, actual) in zip(checkpoints, results, strict=True):
        described.append(
            InitiativeCheckpointProgress(
                value=checkpoint.value,
                date=checkpoint.date,
                state=state or open_state,
                actual=actual,
            )
        )
        if state is None:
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
            checkpoints, [(None, None)] * len(checkpoints)
        ),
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
