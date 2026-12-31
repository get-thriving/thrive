"""Tests for what a client of Stripe must do."""

from jupiter.core.commerce.stripe_client import StripeClient


def test_a_stripe_client_does_what_commerce_asks_of_stripe() -> None:
    """And nothing else: any new call shows up here."""
    assert StripeClient.__abstractmethods__ == {
        "origin",
        "portal_login_url",
        "construct_event",
        "retrieve_subscription",
        "retrieve_customer",
        "list_open_subscription_ids",
        "list_paid_invoices",
        "find_fully_refunded_invoice",
        "retrieve_invoice_page_url",
        "create_customer",
        "stamp_customer",
        "stamp_subscription",
        "stamp_invoice",
        "expire_open_checkout_sessions",
        "create_checkout_session",
        "create_self_hosted_checkout_session",
        "retrieve_checkout_session",
        "create_portal_session",
        "cancel_subscription",
    }
