"""How often a habit or a chore is done, of the times it is due."""

from dataclasses import dataclass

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
from jupiter.framework.base.adate import ADate


@dataclass(frozen=True)
class _Stretch:
    checkpoint: DatedCheckpoint
    from_day: ADate
    done: int
    due: int
    has_begun: bool

    @property
    def percent(self) -> float | None:
        """The percent done, unless nothing was due."""
        return percent_of(self.done, self.due) if self.due > 0 else None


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
        stretches.append(
            _Stretch(
                checkpoint,
                from_day,
                sum(1 for t in to_judge if t.done_on is not None),
                len(to_judge),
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
        start_value=None,
        since=latest.from_day if latest is not None else None,
        done_cnt=latest.done if latest is not None else None,
        total_cnt=latest.due if latest is not None else None,
        holding_since=None,
        holding_until=None,
    )


def _checkpoint_result(moment: InitiativeMoment, stretch: _Stretch) -> CheckpointResult:
    is_over = moment.has_passed(stretch.checkpoint.date)
    if not is_over and not moment.is_settled:
        return CheckpointResult()
    if stretch.percent is None:
        # Finishing early leaves the stretches that never came unreached.
        return CheckpointResult(
            InitiativeCheckpointState.SKIPPED
            if is_over
            else InitiativeCheckpointState.MISSED
        )
    return CheckpointResult(
        (
            InitiativeCheckpointState.REACHED
            if stretch.percent >= stretch.checkpoint.value
            else InitiativeCheckpointState.MISSED
        ),
        stretch.percent,
        done_cnt=stretch.done,
        total_cnt=stretch.due,
    )
