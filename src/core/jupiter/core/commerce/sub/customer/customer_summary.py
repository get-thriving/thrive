"""What a customer sees about themselves in Stripe."""

from jupiter.core.commerce.sub.customer.root import Customer
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.common.email_address import EmailAddress
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.value import CompositeValue, value


@value
class CustomerSummary(CompositeValue):
    """What a customer sees about themselves: who Stripe bills."""

    ref_id: EntityId
    stripe_customer_id: StripeCustomerId
    email: EmailAddress | None

    @staticmethod
    def from_customer(customer: Customer) -> "CustomerSummary":
        """Build the summary of a customer."""
        return CustomerSummary(
            ref_id=customer.ref_id,
            stripe_customer_id=customer.stripe_customer_id,
            email=customer.email,
        )
