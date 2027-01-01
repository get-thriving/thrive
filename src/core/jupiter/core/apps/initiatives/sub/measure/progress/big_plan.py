"""How a big plan is getting done."""

from dataclasses import dataclass

from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.initiatives.sub.measure.progress.judge import (
    nothing_yet,
    on_track_if,
)
from jupiter.core.apps.initiatives.sub.measure.progress.measure_progress import (
    InitiativeMeasureProgress,
)
from jupiter.core.apps.initiatives.sub.measure.progress.moment import InitiativeMoment
from jupiter.core.apps.initiatives.sub.measure.progress.percent import percent_of
from jupiter.core.apps.initiatives.sub.measure.progress.state import (
    InitiativeProgressState,
)
from jupiter.core.apps.initiatives.sub.measure.target.big_plan import (
    InitiativeBigPlanTarget,
)
from jupiter.framework.base.adate import ADate


@dataclass(frozen=True)
class BigPlanStanding:
    """Where a big plan is."""

    status: BigPlanStatus
    done_on: ADate | None
    due_on: ADate | None
    tasks_cnt: int
    done_tasks_cnt: int


def big_plan_progress(
    target: InitiativeBigPlanTarget, moment: InitiativeMoment, standing: BigPlanStanding
) -> InitiativeMeasureProgress:
    """Work out the progress of a big plan, which is all in its being done."""
    if moment.is_before_the_start:
        return nothing_yet([])
    if standing.done_on is not None:
        percent = 100
    elif standing.tasks_cnt > 0:
        percent = percent_of(standing.done_tasks_cnt, standing.tasks_cnt)
    else:
        percent = 0
    return InitiativeMeasureProgress(
        state=_state(target.date or moment.end, moment, standing),
        percent=percent,
        expected_percent=None,
        current=percent,
        expected=None,
        checkpoints=[],
        start_value=None,
        since=None,
        done_cnt=standing.done_tasks_cnt if standing.tasks_cnt > 0 else None,
        total_cnt=standing.tasks_cnt or None,
        holding_since=None,
        holding_until=None,
    )


def _state(
    wanted_by: ADate, moment: InitiativeMoment, standing: BigPlanStanding
) -> InitiativeProgressState:
    if standing.done_on is not None and standing.done_on <= wanted_by:
        return InitiativeProgressState.REACHED
    if (
        standing.status is BigPlanStatus.NOT_DONE
        or moment.is_settled
        or moment.has_passed(wanted_by)
    ):
        return InitiativeProgressState.MISSED
    if standing.due_on is not None and moment.has_passed(standing.due_on):
        return InitiativeProgressState.BEHIND
    if standing.status is BigPlanStatus.NOT_STARTED and standing.done_tasks_cnt == 0:
        return InitiativeProgressState.NOT_STARTED
    return on_track_if(True)
