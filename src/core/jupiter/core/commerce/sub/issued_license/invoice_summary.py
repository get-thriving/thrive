"""What a customer sees about an invoice."""

from jupiter.core.commerce.sub.issued_license.root import IssuedLicense
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.value import CompositeValue, value


@value
class InvoiceSummary(CompositeValue):
    """What a customer sees about an invoice: the period it paid for.

    It is made from the license issued for the invoice, which is the record of
    what was paid for. The license itself, the token, is left out.
    """

    ref_id: EntityId
    subscription_ref_id: EntityId
    stripe_invoice_id: StripeInvoiceId
    channel: LicenseChannel
    seats: LicenseSeats
    # The period the invoice paid for.
    starts_at: Timestamp
    ends_at: Timestamp
    # When the license was taken back, for a refund say.
    revoked_at: Timestamp | None
    issued_time: Timestamp

    @staticmethod
    def from_issued_license(issued_license: IssuedLicense) -> "InvoiceSummary":
        """Build the summary of an invoice."""
        return InvoiceSummary(
            ref_id=issued_license.ref_id,
            subscription_ref_id=issued_license.subscription_ref_id,
            stripe_invoice_id=issued_license.stripe_invoice_id,
            channel=issued_license.channel,
            seats=issued_license.seats,
            starts_at=issued_license.starts_at,
            ends_at=issued_license.ends_at,
            revoked_at=issued_license.revoked_at,
            issued_time=issued_license.created_time,
        )
