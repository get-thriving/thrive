from enum import StrEnum


class PushAnswer(StrEnum):
    DEVICE_GONE = "device-gone"
    SENT = "sent"
    TRY_AGAIN = "try-again"

    def __str__(self) -> str:
        return str(self.value)
