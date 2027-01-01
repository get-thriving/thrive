"""How an outcome or an effort is going, in numbers."""

from jupiter.core.apps.initiatives.sub.measure.progress.checkpoint_progress import (
    InitiativeCheckpointProgress,
)
from jupiter.core.apps.initiatives.sub.measure.progress.state import (
    InitiativeProgressState,
)
from jupiter.framework.base.adate import ADate
from jupiter.framework.value import CompositeValue, value


@value
class InitiativeMeasureProgress(CompositeValue):
    """How an outcome or an effort is going, in numbers.

    The percents, from 0 to 100, are for a bar and the tick on it. The current and
    expected values are the same two in the unit of the checkpoints. The start value is
    what a metric was when it began. The counts are what the current percent is of, and
    since is the day they are counted from, when that is not the start.
    """

    state: InitiativeProgressState
    percent: float
    expected_percent: float | None
    current: float | None
    expected: float | None
    checkpoints: list[InitiativeCheckpointProgress]
    start_value: float | None
    since: ADate | None
    done_cnt: int | None
    total_cnt: int | None
    holding_since: ADate | None
    holding_until: ADate | None
