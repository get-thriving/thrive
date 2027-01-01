from enum import StrEnum


class InitiativeBigPlanTargetKind(StrEnum):
    BIG_PLAN = "big-plan"

    def __str__(self) -> str:
        return str(self.value)
