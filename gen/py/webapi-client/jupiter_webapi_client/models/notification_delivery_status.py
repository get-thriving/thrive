from enum import StrEnum


class NotificationDeliveryStatus(StrEnum):
    DEVICE_GONE = "device-gone"
    SENT = "sent"
    TO_TRY_AGAIN = "to-try-again"
    TRIED = "tried"

    def __str__(self) -> str:
        return str(self.value)
