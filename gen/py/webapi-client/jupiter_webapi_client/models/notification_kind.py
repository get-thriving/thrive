from enum import StrEnum


class NotificationKind(StrEnum):
    HABITS_OF_THE_DAY = "habits-of-the-day"
    STREAK_LAST_CALL = "streak-last-call"

    def __str__(self) -> str:
        return str(self.value)
