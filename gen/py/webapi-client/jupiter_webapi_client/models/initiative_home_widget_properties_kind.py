from enum import StrEnum


class InitiativeHomeWidgetPropertiesKind(StrEnum):
    INITIATIVE = "initiative"

    def __str__(self) -> str:
        return str(self.value)
