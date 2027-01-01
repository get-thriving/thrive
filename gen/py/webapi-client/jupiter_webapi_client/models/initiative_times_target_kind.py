from enum import StrEnum


class InitiativeTimesTargetKind(StrEnum):
    TIMES = "times"

    def __str__(self) -> str:
        return str(self.value)
