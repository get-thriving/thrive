"""Tests for what is shown of a customer."""

from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
from jupiter.core.commerce.sub.customer.customer_summary import CustomerSummary
from jupiter.core.commerce.sub.customer.root import Customer
from jupiter.core.commerce.testing.commerce_world import NOW, context_at
from jupiter.core.commerce.testing.stripe_events import CUSTOMER_ID
from jupiter.core.common.email_address import EmailAddress
from jupiter.framework.base.entity_id import EntityId


def test_a_summary_is_made_from_a_customer() -> None:
    """Its id, its Stripe id and its email."""
    customer = Customer.new_customer(
        context_at(NOW),
        commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
        stripe_customer_id=CUSTOMER_ID,
        user_ref_id=EntityId("1"),
        email=EmailAddress("ada@example.com"),
        stripe_name="Ada",
    ).assign_ref_id(EntityId("5"))

    assert CustomerSummary.from_customer(customer) == CustomerSummary(
        ref_id=EntityId("5"),
        stripe_customer_id=CUSTOMER_ID,
        email=EmailAddress("ada@example.com"),
    )
