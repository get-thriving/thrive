from enum import StrEnum


class InitiativeSmartListTargetKind(StrEnum):
    SMART_LIST = "smart-list"

    def __str__(self) -> str:
        return str(self.value)
