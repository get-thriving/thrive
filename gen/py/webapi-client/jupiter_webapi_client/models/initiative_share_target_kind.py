from enum import StrEnum


class InitiativeShareTargetKind(StrEnum):
    SHARE = "share"

    def __str__(self) -> str:
        return str(self.value)
