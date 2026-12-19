"""Tests for what a customer sees of an invoice."""

from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
from jupiter.core.commerce.sub.issued_license.invoice_summary import InvoiceSummary
from jupiter.core.commerce.sub.issued_license.root import IssuedLicense
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.testing.commerce_world import NOW, context_at, days
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.framework.base.entity_id import EntityId


def _issued() -> IssuedLicense:
    return IssuedLicense.new_issued_license(
        context_at(NOW),
        commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
        subscription_ref_id=EntityId("3"),
        stripe_invoice_id=StripeInvoiceId("in_1TestInvoice"),
        channel=LicenseChannel.HOSTED,
        seats=LicenseSeats(1),
        starts_at=NOW,
        ends_at=days(30),
        token=LicenseTokenText("header.payload.signature"),
        jti=LicenseJti.new_jti(),
    ).assign_ref_id(EntityId("9"))


def test_a_summary_is_the_period_an_invoice_paid_for() -> None:
    """Made from the license issued for it, without the token."""
    summary = InvoiceSummary.from_issued_license(_issued())

    assert summary == InvoiceSummary(
        ref_id=EntityId("9"),
        subscription_ref_id=EntityId("3"),
        stripe_invoice_id=StripeInvoiceId("in_1TestInvoice"),
        channel=LicenseChannel.HOSTED,
        seats=LicenseSeats(1),
        starts_at=NOW,
        ends_at=days(30),
        revoked_at=None,
        issued_time=NOW,
    )


def test_a_refunded_invoice_shows_when_its_license_was_taken_back() -> None:
    """The revocation time comes along."""
    revoked = _issued().revoke(context_at(days(2)))

    assert InvoiceSummary.from_issued_license(revoked).revoked_at == days(2)
