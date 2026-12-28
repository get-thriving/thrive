"""What a habit's inbox tasks were last generated from (ADR 0029)."""

from jupiter.core.apps.habits.repeats_strategy import HabitRepeatsStrategy
from jupiter.core.apps.habits.sub.habit.name import HabitName
from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.value import CompositeValue, value


@value
class HabitSyncedState(CompositeValue):
    """The fields of a habit that its inbox tasks are made from, as last synced.

    Exactly what the gen copies onto the tasks: the name, the gen params, whether
    it is key and how it repeats. Its scheduling params are not copied onto the
    tasks, nor is its life plan, so a change to them leaves the habit in sync.
    """

    name: HabitName
    is_key: bool
    gen_params: RecurringTaskGenParams
    repeats_strategy: HabitRepeatsStrategy | None
    repeats_in_period_count: int | None
    synced_time: Timestamp

    def same_values_as(self, other: "HabitSyncedState") -> bool:
        """Whether both hold the same values, whenever they were taken."""
        return (
            self.name == other.name
            and self.is_key == other.is_key
            and self.gen_params == other.gen_params
            and self.repeats_strategy == other.repeats_strategy
            and self.repeats_in_period_count == other.repeats_in_period_count
        )
