"""The result of recording a task in the streaks of a user."""

from jupiter.core.gamification.user_streak_overview import UserStreakOverview
from jupiter.framework.value import CompositeValue, value


@value
class RecordStreakResult(CompositeValue):
    """The result of recording a task in the streaks of a user."""

    # Whether the task made today count, for each of the streaks.
    has_new_any_task_day: bool
    has_new_any_habit_day: bool
    streak_overview: UserStreakOverview
