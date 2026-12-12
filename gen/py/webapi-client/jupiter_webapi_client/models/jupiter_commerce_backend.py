from enum import StrEnum


class JupiterCommerceBackend(StrEnum):
    NOOP = "noop"
    STRIPE = "stripe"

    def __str__(self) -> str:
        return str(self.value)
