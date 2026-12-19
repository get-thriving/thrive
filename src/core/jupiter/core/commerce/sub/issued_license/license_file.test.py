"""Tests for a license file."""

from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
from jupiter.core.commerce.sub.issued_license.license_file import (
    LICENSE_FILE_EXTENSION,
    LicenseFile,
)
from jupiter.core.commerce.sub.issued_license.root import IssuedLicense
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.testing.commerce_world import NOW, context_at, days
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.framework.base.entity_id import EntityId


def test_a_file_is_named_for_the_day_its_license_runs_to() -> None:
    """So the files of successive renewals don't overwrite one another."""
    issued = IssuedLicense.new_issued_license(
        context_at(NOW),
        commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
        subscription_ref_id=EntityId("3"),
        stripe_invoice_id=StripeInvoiceId("in_1TestInvoice"),
        channel=LicenseChannel.SELF_HOSTED,
        seats=LicenseSeats(5),
        starts_at=NOW,
        ends_at=days(365),
        token=LicenseTokenText("header.payload.signature"),
        jti=LicenseJti.new_jti(),
    )

    license_file = LicenseFile.from_issued_license(issued, LicenseeName("Acme"))

    assert license_file.file_name == f"thrive-{days(365).as_date()}.thrive-license"
    assert license_file.file_name.endswith(LICENSE_FILE_EXTENSION)
    assert license_file.text == issued.token
    assert license_file.licensee_name == LicenseeName("Acme")
    assert license_file.ends_at == days(365)
