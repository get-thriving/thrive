from enum import StrEnum


class WidgetType(StrEnum):
    CALENDAR_DAY = "calendar-day"
    CHORE_INBOX_TASKS = "chore-inbox-tasks"
    COLLABORATION = "collaboration"
    GAMIFICATION_HISTORY_MONTHLY = "gamification-history-monthly"
    GAMIFICATION_HISTORY_WEEKLY = "gamification-history-weekly"
    GAMIFICATION_OVERVIEW = "gamification-overview"
    GAMIFICATION_STREAK = "gamification-streak"
    HABIT_INBOX_TASKS = "habit-inbox-tasks"
    INITIATIVE = "initiative"
    INITIATIVES_IN_PROGRESS = "initiatives-in-progress"
    KEY_BIG_PLANS_PROGRESS = "key-big-plans-progress"
    KEY_HABITS_STREAKS = "key-habits-streaks"
    LIFE_CHAPTERS = "life-chapters"
    LIFE_VISION = "life-vision"
    LIFE_WEEKS = "life-weeks"
    MOTD = "motd"
    RANDOM_CHORE = "random-chore"
    RANDOM_HABIT = "random-habit"
    SCHEDULE_DAY = "schedule-day"
    TIME_PLAN_VIEW = "time-plan-view"
    TODO_INBOX_TASKS = "todo-inbox-tasks"
    UPCOMING_BIRTHDAYS = "upcoming-birthdays"

    def __str__(self) -> str:
        return str(self.value)
