from enum import StrEnum


class NotificationOutcome(StrEnum):
    NOTHING_TO_SAY = "nothing-to-say"
    NUDGED = "nudged"

    def __str__(self) -> str:
        return str(self.value)
