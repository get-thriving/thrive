"""An overview of the streaks of a user."""

from jupiter.core.gamification.user_streak import UserStreak
from jupiter.framework.base.adate import ADate
from jupiter.framework.value import CompositeValue, value


@value
class UserStreakOverview(CompositeValue):
    """An overview of the streaks of a user."""

    # The day it is for the user.
    today: ADate
    any_task: UserStreak
    # None if the workspace does not have habits.
    any_habit: UserStreak | None
    # The last day of the vacation the user is on, if they are.
    vacation_until: ADate | None
