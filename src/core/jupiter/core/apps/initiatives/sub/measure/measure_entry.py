"""An outcome or an effort with what it is of and how it is going."""

from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.initiatives.sub.measure.progress.measure_progress import (
    InitiativeMeasureProgress,
)
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.smart_lists.root import SmartList
from jupiter.framework.use_case_io import UseCaseResultBase, use_case_result_part


@use_case_result_part
class InitiativeMeasureEntry(UseCaseResultBase):
    """An outcome or an effort with what it is of and how it is going.

    One of the subjects is there, with the progress, unless the user can no longer
    see it. Then there is only the measure.
    """

    measure: InitiativeMeasure
    metric: Metric | None
    smart_list: SmartList | None
    big_plan: BigPlan | None
    habit: Habit | None
    chore: Chore | None
    progress: InitiativeMeasureProgress | None
