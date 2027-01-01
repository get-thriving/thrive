from enum import StrEnum


class InitiativeProgressState(StrEnum):
    BEHIND = "behind"
    HOLDING = "holding"
    MISSED = "missed"
    NOT_STARTED = "not-started"
    NO_DATA = "no-data"
    ON_TRACK = "on-track"
    REACHED = "reached"

    def __str__(self) -> str:
        return str(self.value)
