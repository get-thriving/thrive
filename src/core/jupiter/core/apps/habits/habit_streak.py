"""How a habit is going."""

from jupiter.core.common.streak_run import StreakRun
from jupiter.framework.value import CompositeValue, value


@value
class HabitStreak(CompositeValue):
    """How a habit is going, counted in the days its tasks were for."""

    # The run that goes on, which a period not over yet does not end. None if
    # there is none.
    current_run: StreakRun | None
    best_run: StreakRun | None
