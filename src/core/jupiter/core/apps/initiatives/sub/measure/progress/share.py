"""How often a habit or a chore is done, of the times it is due."""

from dataclasses import dataclass

from jupiter.core.apps.initiatives.sub.measure.progress.checkpoint_state import (
    InitiativeCheckpointState,
)
from jupiter.core.apps.initiatives.sub.measure.progress.due_task import DueTask
from jupiter.core.apps.initiatives.sub.measure.progress.judge import (
    describe_checkpoints,
    nothing_yet,
    on_track_if,
    settled_state,
)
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
from jupiter.core.apps.initiatives.sub.measure.target.share import InitiativeShareTarget


@dataclass(frozen=True)
class _Stretch:
    checkpoint: DatedCheckpoint
    percent: float | None  # None when nothing was due
    has_begun: bool


def share_progress(
    target: InitiativeShareTarget, moment: InitiativeMoment, tasks: list[DueTask]
) -> InitiativeMeasureProgress:
    """Work out how often something is done.

    Each checkpoint looks only at the stretch since the one before, so that a slow
    beginning does not hide getting better.
    """
    checkpoints = resolve_checkpoints(target.checkpoints, moment.end)
    if moment.is_before_the_start:
        return nothing_yet(checkpoints)

    stretches = []
    from_day = moment.start
    for checkpoint in checkpoints:
        to_judge = [
            t
            for t in tasks
            if from_day <= t.due_on <= checkpoint.date
            and t.is_to_judge(moment.open_day)
        ]
        done = sum(1 for t in to_judge if t.done_on is not None)
        stretches.append(
            _Stretch(
                checkpoint,
                percent_of(done, len(to_judge)) if to_judge else None,
                from_day <= moment.day,
            )
        )
        from_day = checkpoint.date.next_day()

    described = describe_checkpoints(
        checkpoints, [_checkpoint_result(moment, s) for s in stretches]
    )
    # On the first days of a stretch nothing was due yet, and the one before says more.
    told = [s for s in stretches if s.has_begun and s.percent is not None]
    latest = told[-1] if told else None
    current = latest.percent if latest else None
    expected = (latest or stretches[0]).checkpoint.value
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
        holding_since=None,
        holding_until=None,
    )


def _checkpoint_result(
    moment: InitiativeMoment, stretch: _Stretch
) -> tuple[InitiativeCheckpointState | None, float | None]:
    is_over = moment.has_passed(stretch.checkpoint.date)
    if not is_over and not moment.is_settled:
        return None, None
    if stretch.percent is None:
        # Finishing early leaves the stretches that never came unreached.
        return (
            InitiativeCheckpointState.SKIPPED
            if is_over
            else InitiativeCheckpointState.MISSED
        ), None
    return (
        InitiativeCheckpointState.REACHED
        if stretch.percent >= stretch.checkpoint.value
        else InitiativeCheckpointState.MISSED
    ), stretch.percent
