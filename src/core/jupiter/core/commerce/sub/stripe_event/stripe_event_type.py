"""The type of an event in Stripe that commerce acts on."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class StripeEventType(EnumValue):
    """The type of an event in Stripe that commerce acts on.

    Stripe has many more types, and adds them over time, but the webhook endpoint
    in infra/stripe/main.tf asks for exactly these (a test keeps the two together),
    and a delivery of any other type is ignored.
    """

    CHECKOUT_SESSION_COMPLETED = "checkout.session.completed"
    INVOICE_PAID = "invoice.paid"
    CUSTOMER_SUBSCRIPTION_UPDATED = "customer.subscription.updated"
    CUSTOMER_SUBSCRIPTION_DELETED = "customer.subscription.deleted"
    CHARGE_REFUNDED = "charge.refunded"
