"""Tests for turning how each checkpoint went into progress."""

import pytest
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
from jupiter.core.apps.initiatives.sub.measure.progress.resolve_checkpoints import (
    DatedCheckpoint,
)
from jupiter.core.apps.initiatives.sub.measure.progress.state import (
    InitiativeProgressState,
)
from jupiter.framework.base.adate import ADate

_DAY = ADate.from_str("2026-02-25")
_THREE = [
    DatedCheckpoint(90, ADate.from_str("2026-03-01")),
    DatedCheckpoint(87, ADate.from_str("2026-06-01")),
    DatedCheckpoint(85, ADate.from_str("2026-09-01")),
]


def test_the_first_open_checkpoint_is_next() -> None:
    """And the ones after it are later."""
    described = describe_checkpoints(
        _THREE,
        [
            CheckpointResult(
                InitiativeCheckpointState.MISSED, 91, _DAY, done_cnt=1, total_cnt=2
            ),
            CheckpointResult(),
            CheckpointResult(),
        ],
    )

    assert [(c.value, c.state.value, c.actual) for c in described] == [
        (90, "missed", 91),
        (87, "next", None),
        (85, "later", None),
    ]
    missed = described[0]
    assert (missed.actual_on, missed.done_cnt, missed.total_cnt) == (_DAY, 1, 2)


def test_before_the_start_there_is_only_where_it_is() -> None:
    """And no expectation."""
    progress = nothing_yet(_THREE, 94)

    assert progress.state is InitiativeProgressState.NOT_STARTED
    assert (progress.percent, progress.expected_percent) == (0, None)
    assert (progress.current, progress.expected) == (94, None)
    assert [c.state.value for c in progress.checkpoints] == ["next", "later", "later"]


@pytest.mark.parametrize(
    ("last", "state"),
    [
        (InitiativeCheckpointState.REACHED, InitiativeProgressState.REACHED),
        (InitiativeCheckpointState.MISSED, InitiativeProgressState.MISSED),
        (InitiativeCheckpointState.SKIPPED, InitiativeProgressState.NO_DATA),
        (InitiativeCheckpointState.NEXT, None),
        (InitiativeCheckpointState.LATER, None),
    ],
)
def test_the_last_checkpoint_settles_it(
    last: InitiativeCheckpointState, state: InitiativeProgressState | None
) -> None:
    """One missed on the way can still be made up for."""
    assert settled_state(last) is state


def test_it_is_on_track_or_behind() -> None:
    """There is nothing in between."""
    assert on_track_if(True) is InitiativeProgressState.ON_TRACK
    assert on_track_if(False) is InitiativeProgressState.BEHIND
