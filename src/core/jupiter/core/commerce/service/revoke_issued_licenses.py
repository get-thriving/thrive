"""Take back the licenses issued for an invoice, after a refund."""

import logging

from jupiter.core.commerce.sub.issued_license.root import (
    IssuedLicense,
    IssuedLicenseRepository,
)
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.license import LicenseRepository
from jupiter.core.licensing.status import LicenseStatus
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainStorageEngine

LOGGER = logging.getLogger(__name__)


class RevokeIssuedLicensesService:
    """Revoke the license issued for an invoice, and the one installed from it.

    The installed one is found by its `jti`, which is all that ties it to the
    issued one, and only a hosted license has one (a self-hosted license is a
    file somewhere else, which this can't reach). Revoking what is already revoked
    changes nothing, so a refund delivered twice is harmless.
    """

    def __init__(self, domain_storage_engine: DomainStorageEngine) -> None:
        """Constructor."""
        self._domain_storage_engine = domain_storage_engine

    async def do_it(
        self, ctx: DomainContext, stripe_invoice_id: StripeInvoiceId
    ) -> int:
        """Revoke what the invoice bought, and say how many licenses were issued for it."""
        async with self._domain_storage_engine.get_unit_of_work() as uow:
            issued_licenses = await uow.get(
                IssuedLicenseRepository
            ).find_all_for_stripe_invoice(stripe_invoice_id)
            for issued_license in issued_licenses:
                revoked = issued_license.revoke(ctx)
                if revoked is not issued_license:
                    await uow.get_for(IssuedLicense).save(revoked)
                if issued_license.channel != LicenseChannel.HOSTED:
                    continue
                installed = await uow.get(LicenseRepository).find_by_jti(
                    issued_license.jti
                )
                if installed is not None and installed.status != LicenseStatus.REVOKED:
                    await uow.get(LicenseRepository).save(installed.revoke(ctx))
                    LOGGER.info(
                        "Revoked license %s for refunded invoice %s",
                        issued_license.jti,
                        stripe_invoice_id,
                    )
        return len(issued_licenses)
