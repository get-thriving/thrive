from enum import StrEnum


class StripeEventType(StrEnum):
    CHARGE_REFUNDED = "charge.refunded"
    CHECKOUT_SESSION_COMPLETED = "checkout.session.completed"
    CUSTOMER_SUBSCRIPTION_DELETED = "customer.subscription.deleted"
    CUSTOMER_SUBSCRIPTION_UPDATED = "customer.subscription.updated"
    INVOICE_PAID = "invoice.paid"

    def __str__(self) -> str:
        return str(self.value)
