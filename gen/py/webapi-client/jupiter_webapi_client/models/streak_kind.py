from enum import StrEnum


class StreakKind(StrEnum):
    ANY_HABIT = "any-habit"
    ANY_TASK = "any-task"

    def __str__(self) -> str:
        return str(self.value)
