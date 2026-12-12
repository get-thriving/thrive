from enum import StrEnum


class StripeWebhookOutcome(StrEnum):
    DUPLICATE = "duplicate"
    HANDLED = "handled"
    IGNORED = "ignored"

    def __str__(self) -> str:
        return str(self.value)
