from enum import StrEnum


class InitiativeCheckpointState(StrEnum):
    LATER = "later"
    MISSED = "missed"
    NEXT = "next"
    REACHED = "reached"
    SKIPPED = "skipped"

    def __str__(self) -> str:
        return str(self.value)
