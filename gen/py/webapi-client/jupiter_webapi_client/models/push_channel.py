from enum import StrEnum


class PushChannel(StrEnum):
    APPLE = "apple"
    FIREBASE = "firebase"
    WEB_PUSH = "web-push"

    def __str__(self) -> str:
        return str(self.value)
