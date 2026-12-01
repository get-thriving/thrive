"""A customer, as Stripe has it right now."""

from dataclasses import dataclass

from jupiter.core.commerce.stripe_customer_id import StripeCustomerId


@dataclass(frozen=True)
class StripeCustomerSnapshot:
    """A customer, as Stripe has it right now."""

    customer_id: StripeCustomerId
    email: str | None
    name: str | None
    # What was put on the customer when it was created. Hosted customers carry
    # the ref id of their user.
    metadata: dict[str, str]
