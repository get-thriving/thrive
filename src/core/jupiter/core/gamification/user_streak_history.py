"""The last days of the streaks of a user."""

from jupiter.core.gamification.user_streak_at_date import UserStreakAtDate
from jupiter.framework.value import CompositeValue, value


@value
class UserStreakHistory(CompositeValue):
    """The last days of the streaks of a user."""

    # Every day from a Monday until today, oldest first.
    days: list[UserStreakAtDate]
