"""Stripe was asked something while commerce is off."""


class StripeNotConfiguredError(Exception):
    """Raised when something asks Stripe for anything while `COMMERCE` is `noop`."""
