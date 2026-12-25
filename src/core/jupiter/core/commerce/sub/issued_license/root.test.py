"""Tests for a license that commerce issued."""

from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
from jupiter.core.commerce.sub.issued_license.root import IssuedLicense
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.testing.commerce_world import NOW, context_at
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp

PERIOD_END = Timestamp.from_unix_timestamp(1_802_592_000)


def test_an_issued_license_is_revoked_once() -> None:
    issued = IssuedLicense.new_issued_license(
        context_at(NOW),
        commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
        subscription_ref_id=EntityId("3"),
        stripe_invoice_id=StripeInvoiceId("in_1TestInvoice"),
        channel=LicenseChannel.HOSTED,
        seats=LicenseSeats(1),
        starts_at=NOW,
        ends_at=PERIOD_END,
        token=LicenseTokenText("header.payload.signature"),
        jti=LicenseJti.new_jti(),
    )
    assert not issued.is_revoked

    revoked = issued.revoke(context_at(NOW.add_minutes(10)))
    revoked_again = revoked.revoke(context_at(NOW.add_minutes(20)))

    assert revoked.is_revoked
    assert revoked.revoked_at == NOW.add_minutes(10)
    assert revoked_again is revoked
