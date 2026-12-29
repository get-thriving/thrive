"""What a day was for the streaks of a user."""

from jupiter.framework.base.adate import ADate
from jupiter.framework.value import CompositeValue, value


@value
class UserStreakAtDate(CompositeValue):
    """What a day was for the streaks of a user."""

    date: ADate
    inbox_task_cnt: int
    # How many of the above are of a habit.
    habit_inbox_task_cnt: int
    is_vacation: bool
