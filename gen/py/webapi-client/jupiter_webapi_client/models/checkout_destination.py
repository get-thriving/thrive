from enum import StrEnum


class CheckoutDestination(StrEnum):
    CHECKOUT = "checkout"
    PORTAL = "portal"

    def __str__(self) -> str:
        return str(self.value)
