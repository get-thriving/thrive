"""Tests for a customer, as Stripe knows them."""

import pytest
from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
from jupiter.core.commerce.sub.customer.root import Customer
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId

_CUS = StripeCustomerId("cus_1")
_EMAIL = EmailAddress("buyer@example.com")


@pytest.mark.parametrize(
    ("email", "stripe_name", "name"),
    [
        (_EMAIL, "  Ada Lovelace ", "Ada Lovelace"),
        (_EMAIL, "   ", "buyer@example.com"),
        (_EMAIL, None, "buyer@example.com"),
        (None, None, "cus_1"),
        (None, "x" * 150, "x" * 100),
    ],
)
def test_a_customer_is_named_by_name_then_email_then_stripe_id(
    email: EmailAddress | None, stripe_name: str | None, name: str
) -> None:
    """The name Stripe has, trimmed and cut short, or the next best thing."""
    assert str(Customer.name_for(_CUS, email, stripe_name)) == name


def test_a_hosted_customer_is_a_user() -> None:
    """The mirror keeps who it is, and where Stripe has them."""
    customer = Customer.new_customer(
        make_domain_context(),
        commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
        stripe_customer_id=_CUS,
        user_ref_id=EntityId("5"),
        email=_EMAIL,
        stripe_name="Ada",
    )

    assert customer.commerce_domain.ref_id == THE_COMMERCE_DOMAIN_REF_ID
    assert customer.stripe_customer_id == _CUS
    assert customer.user_ref_id == EntityId("5")
    assert customer.email == _EMAIL
    assert str(customer.name) == "Ada"


def test_refreshing_takes_what_stripe_says_and_keeps_the_user() -> None:
    """A new address and no name: the name falls back to the address."""
    customer = Customer.new_customer(
        make_domain_context(),
        commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
        stripe_customer_id=_CUS,
        user_ref_id=EntityId("5"),
        email=_EMAIL,
        stripe_name="Ada",
    )

    refreshed = customer.refresh(
        make_domain_context(), email=EmailAddress("new@example.com"), stripe_name=None
    )

    assert refreshed.email == EmailAddress("new@example.com")
    assert str(refreshed.name) == "new@example.com"
    assert refreshed.user_ref_id == EntityId("5")
