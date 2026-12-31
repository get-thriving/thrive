from enum import StrEnum


class SelfHostedCheckoutState(StrEnum):
    NOT_PAID = "not-paid"
    READY = "ready"
    REFUNDED = "refunded"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
