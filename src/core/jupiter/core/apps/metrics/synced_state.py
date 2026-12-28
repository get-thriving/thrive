"""What a metric's collection tasks were last generated from (ADR 0029)."""

from jupiter.core.apps.metrics.name import MetricName
from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.value import CompositeValue, value


@value
class MetricSyncedState(CompositeValue):
    """The fields of a metric that its collection tasks are made from, as last synced.

    Exactly what the gen copies onto the tasks: the name and the collection
    params, whose absence means it has no tasks. The rest (its icon, direction,
    unit, scheduling params) is not copied onto them, so a change to it leaves
    the metric in sync.
    """

    name: MetricName
    collection_params: RecurringTaskGenParams | None
    synced_time: Timestamp

    def same_values_as(self, other: "MetricSyncedState") -> bool:
        """Whether both hold the same values, whenever they were taken.

        Without collection params there are no tasks, so the name is then
        nothing they were made from.
        """
        if self.collection_params is None and other.collection_params is None:
            return True
        return (
            self.name == other.name
            and self.collection_params == other.collection_params
        )
