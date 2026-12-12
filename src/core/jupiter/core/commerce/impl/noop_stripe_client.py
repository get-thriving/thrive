"""The Stripe client of a deployment that doesn't sell anything."""

from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.stripe_origin import StripeOrigin
from jupiter.core.commerce.sub.customer.stripe_checkout_session_id import (
    StripeCheckoutSessionId,
)
from jupiter.core.commerce.sub.customer.stripe_checkout_session_snapshot import (
    StripeCheckoutSessionSnapshot,
)
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.sub.customer.stripe_customer_snapshot import (
    StripeCustomerSnapshot,
)
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.issued_license.stripe_invoice_snapshot import (
    StripeInvoiceSnapshot,
)
from jupiter.core.commerce.sub.stripe_event.stripe_charge_id import StripeChargeId
from jupiter.core.commerce.sub.stripe_event.stripe_webhook_event import (
    StripeWebhookEvent,
)
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.core.commerce.sub.subscription.stripe_subscription_snapshot import (
    StripeSubscriptionSnapshot,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.common.url import URL
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.framework.base.entity_id import EntityId

_OFF = "Commerce is off: COMMERCE is noop"


class NoopStripeClient(StripeClient):
    """A Stripe client for `COMMERCE=noop`: there is no Stripe, so asking fails.

    Nothing that sells reaches it, as those use cases are only offered where
    commerce is on. It is there so that the ports are always complete.
    """

    @property
    def origin(self) -> StripeOrigin:
        """There is nothing to stamp when commerce is off."""
        raise StripeClient.NotConfiguredError(_OFF)

    @property
    def portal_login_url(self) -> URL | None:
        """There is no portal when commerce is off."""
        return None

    def construct_event(
        self, payload: bytes, signature_header: str | None
    ) -> StripeWebhookEvent | None:
        """There are no webhooks when commerce is off."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def retrieve_subscription(
        self, subscription_id: StripeSubscriptionId
    ) -> StripeSubscriptionSnapshot:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def retrieve_customer(
        self, customer_id: StripeCustomerId
    ) -> StripeCustomerSnapshot:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def list_open_subscription_ids(
        self, customer_id: StripeCustomerId | None = None
    ) -> list[StripeSubscriptionId]:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def list_paid_invoices(
        self, subscription_id: StripeSubscriptionId
    ) -> list[StripeInvoiceSnapshot]:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def find_fully_refunded_invoice(
        self, charge_id: StripeChargeId
    ) -> StripeInvoiceId | None:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def retrieve_invoice_page_url(
        self, invoice_id: StripeInvoiceId
    ) -> URL | None:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def create_customer(
        self,
        email: EmailAddress,
        name: str,
        user_ref_id: EntityId,
        test_clock_id: str | None = None,
    ) -> StripeCustomerId:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def expire_open_checkout_sessions(
        self, customer_id: StripeCustomerId
    ) -> StripeCheckoutSessionId | None:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def create_checkout_session(
        self,
        customer_id: StripeCustomerId,
        price_lookup_key: PriceLookupKey,
        customer_ref_id: EntityId,
        licensee_name: LicenseeName | None,
        success_url: SystemUrl,
        cancel_url: SystemUrl,
        previous_session_id: StripeCheckoutSessionId | None,
    ) -> URL:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def create_self_hosted_checkout_session(
        self,
        licensee_name: LicenseeName,
        success_url: SystemUrl,
        cancel_url: SystemUrl,
    ) -> URL:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def retrieve_checkout_session(
        self, session_id: StripeCheckoutSessionId
    ) -> StripeCheckoutSessionSnapshot | None:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def create_portal_session(
        self, customer_id: StripeCustomerId, return_url: SystemUrl
    ) -> URL:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def stamp_customer(self, customer_id: StripeCustomerId) -> None:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def stamp_subscription(self, subscription_id: StripeSubscriptionId) -> None:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def stamp_invoice(self, invoice_id: StripeInvoiceId) -> None:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def cancel_subscription(self, subscription_id: StripeSubscriptionId) -> None:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)
