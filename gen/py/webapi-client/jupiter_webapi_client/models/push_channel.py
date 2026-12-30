from enum import StrEnum


class PushChannel(StrEnum):
    WEB_PUSH = "web-push"

    def __str__(self) -> str:
        return str(self.value)
