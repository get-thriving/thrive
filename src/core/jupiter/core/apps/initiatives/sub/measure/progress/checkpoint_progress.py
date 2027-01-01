"""How one checkpoint of an outcome or an effort went."""

from jupiter.core.apps.initiatives.sub.measure.progress.checkpoint_state import (
    InitiativeCheckpointState,
)
from jupiter.framework.base.adate import ADate
from jupiter.framework.value import CompositeValue, value


@value
class InitiativeCheckpointProgress(CompositeValue):
    """How one checkpoint went: what was wanted by when, and what there was.

    The day is that of what there was, for a metric. The counts are of the stretch
    that leads to the checkpoint, for a share of the times something is due.
    """

    value: float
    date: ADate
    state: InitiativeCheckpointState
    actual: float | None
    actual_on: ADate | None
    done_cnt: int | None
    total_cnt: int | None
