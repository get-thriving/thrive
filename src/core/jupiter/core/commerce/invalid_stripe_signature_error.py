"""The signature of a webhook delivery was not Stripe's."""


class InvalidStripeSignatureError(Exception):
    """Raised when a webhook delivery doesn't carry a valid Stripe signature."""
