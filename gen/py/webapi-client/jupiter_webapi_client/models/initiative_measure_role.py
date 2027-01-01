from enum import StrEnum


class InitiativeMeasureRole(StrEnum):
    EFFORT = "effort"
    OUTCOME = "outcome"

    def __str__(self) -> str:
        return str(self.value)
