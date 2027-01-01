from enum import StrEnum


class InitiativeStatus(StrEnum):
    FINISHED = "finished"
    IN_PROGRESS = "in-progress"
    NOT_STARTED = "not-started"

    def __str__(self) -> str:
        return str(self.value)
