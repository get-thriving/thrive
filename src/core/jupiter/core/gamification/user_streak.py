"""How a user stands with a streak."""

from jupiter.core.common.streak_run import StreakRun
from jupiter.framework.value import CompositeValue, value


@value
class UserStreak(CompositeValue):
    """How a user stands with a streak."""

    # The run that goes on, which a day not over yet does not end. None if
    # there is none.
    current_run: StreakRun | None
    # The run before, when none goes on.
    last_run: StreakRun | None
    best_run: StreakRun | None
    # Whether today is already in the run.
    has_today: bool
