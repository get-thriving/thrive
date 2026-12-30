from enum import StrEnum


class JupiterNotificationsBackend(StrEnum):
    NOOP = "noop"
    PUSH = "push"

    def __str__(self) -> str:
        return str(self.value)
