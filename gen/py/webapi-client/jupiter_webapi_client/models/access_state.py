from enum import StrEnum


class AccessState(StrEnum):
    GRACE = "grace"
    LICENSED = "licensed"
    READ_ONLY = "read-only"
    TRIAL = "trial"

    def __str__(self) -> str:
        return str(self.value)
