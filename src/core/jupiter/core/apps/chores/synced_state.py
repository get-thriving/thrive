"""What a chore's inbox tasks were last generated from (ADR 0029)."""

from jupiter.core.apps.chores.name import ChoreName
from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.value import CompositeValue, value


@value
class ChoreSyncedState(CompositeValue):
    """The fields of a chore that its inbox tasks are made from, as last synced.

    Exactly what the gen copies onto the tasks: the name, whether it is key and
    the gen params. The rest only says whether a task is made at all (its dates,
    whether it is a must do, whether it is suspended) or is not copied onto the
    tasks (its scheduling params, its life plan), so a change to them leaves the
    chore in sync.
    """

    name: ChoreName
    is_key: bool
    gen_params: RecurringTaskGenParams
    synced_time: Timestamp

    def same_values_as(self, other: "ChoreSyncedState") -> bool:
        """Whether both hold the same values, whenever they were taken."""
        return (
            self.name == other.name
            and self.is_key == other.is_key
            and self.gen_params == other.gen_params
        )
