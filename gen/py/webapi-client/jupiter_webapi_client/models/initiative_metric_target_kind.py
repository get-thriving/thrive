from enum import StrEnum


class InitiativeMetricTargetKind(StrEnum):
    METRIC = "metric"

    def __str__(self) -> str:
        return str(self.value)
