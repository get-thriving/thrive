"""A license that commerce signed."""

import abc

from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    LeafSupportEntity,
    ParentLink,
    create_entity_action,
    entity,
    update_entity_action,
)
from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.secure import secure_class
from jupiter.framework.storage.repository import (
    EntityAlreadyExistsError,
    EntityNotFoundError,
    LeafEntityRepository,
)


@entity("CommerceDomain")
@secure_class
@only_in_realm(DatabaseRealm)
class IssuedLicense(LeafSupportEntity):
    """A license commerce signed, for one paid period of a subscription.

    It is the record of what was sold: the token, the `jti` that ties it to the
    license installed from it, the subscription and invoice it came from, and
    whether it was revoked, for a refund say. There is at most one for a
    subscription and an invoice, which is what makes issuing idempotent.
    """

    commerce_domain: ParentLink
    subscription_ref_id: EntityId
    stripe_invoice_id: StripeInvoiceId
    channel: LicenseChannel
    seats: LicenseSeats
    starts_at: Timestamp
    ends_at: Timestamp
    token: LicenseTokenText
    jti: LicenseJti
    revoked_at: Timestamp | None
    # When the file was last emailed to the buyer, for a self-hosted license: by
    # the delivery that follows issuing it, or by the buyer asking for it. None
    # until it was, which is what tells delivery it still has something to send.
    last_emailed_at: Timestamp | None

    @staticmethod
    @create_entity_action
    def new_issued_license(
        ctx: DomainContext,
        commerce_domain_ref_id: EntityId,
        subscription_ref_id: EntityId,
        stripe_invoice_id: StripeInvoiceId,
        channel: LicenseChannel,
        seats: LicenseSeats,
        starts_at: Timestamp,
        ends_at: Timestamp,
        token: LicenseTokenText,
        jti: LicenseJti,
    ) -> "IssuedLicense":
        """Record a license that was signed."""
        return IssuedLicense._create(
            ctx,
            name=EntityName(f"Issued license {jti}"),
            commerce_domain=ParentLink(commerce_domain_ref_id),
            subscription_ref_id=subscription_ref_id,
            stripe_invoice_id=stripe_invoice_id,
            channel=channel,
            seats=seats,
            starts_at=starts_at,
            ends_at=ends_at,
            token=token,
            jti=jti,
            revoked_at=None,
            last_emailed_at=None,
        )

    @update_entity_action
    def revoke(self, ctx: DomainContext) -> "IssuedLicense":
        """Take it back, for example after a refund. Revoking twice changes nothing."""
        if self.revoked_at is not None:
            return self
        return self._new_version(ctx, revoked_at=ctx.action_timestamp)

    @update_entity_action
    def mark_emailed(self, ctx: DomainContext) -> "IssuedLicense":
        """Note that the file was just emailed to the buyer."""
        return self._new_version(ctx, last_emailed_at=ctx.action_timestamp)

    @property
    def is_revoked(self) -> bool:
        """Whether it was taken back."""
        return self.revoked_at is not None


class IssuedLicenseNotFoundError(EntityNotFoundError):
    """Error raised when an issued license is not found."""


class IssuedLicenseAlreadyExistsError(EntityAlreadyExistsError):
    """Error raised when an issued license already exists."""


class IssuedLicenseRepository(LeafEntityRepository[IssuedLicense], abc.ABC):
    """A repository for issued licenses."""

    @abc.abstractmethod
    async def find_by_subscription_and_invoice(
        self, subscription_ref_id: EntityId, stripe_invoice_id: StripeInvoiceId
    ) -> IssuedLicense | None:
        """The license issued for this paid period of a subscription, if any."""

    @abc.abstractmethod
    async def find_all_for_subscription(
        self, subscription_ref_id: EntityId
    ) -> list[IssuedLicense]:
        """The licenses issued for a subscription, newest first."""

    @abc.abstractmethod
    async def find_all_for_stripe_invoice(
        self, stripe_invoice_id: StripeInvoiceId
    ) -> list[IssuedLicense]:
        """The licenses issued for an invoice: one for each subscription it is of."""
