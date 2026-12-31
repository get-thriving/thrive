"""The port to Stripe."""

import abc
from typing import Final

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


class StripeClient(abc.ABC):
    """What commerce asks of Stripe.

    Stripe owns the state, and this is the only place that talks to it. The
    implementations are `stripe` and `noop`, picked by `COMMERCE` (ADR 0024).
    Everything it hands back is a plain value, so that nothing else depends on
    the SDK.
    """

    # The one version of Stripe's API that everything here is written against:
    # the client sends it with every request, and the webhook endpoint in
    # infra/stripe/main.tf asks for the same, so that what Stripe pushes and what
    # commerce fetches have the same shape. It is the one the pinned SDK was
    # generated for. On it, the end of the current period lives on the
    # subscription item and not on the subscription. Moving it is a decision:
    # change it here and in Terraform, together with the SDK.
    API_VERSION: Final[str] = "2026-11-18.endive"

    # The route Stripe pushes its events to, served by the webhooks service. The
    # URL of the webhook endpoint in Stripe is this on that service's host, and
    # comes from `STRIPE_PROD_WEBHOOK_URL` in `infra/Config.infra`. A test keeps
    # the two together.
    WEBHOOK_ROUTE: Final[str] = "/commerce/stripe-webhook"

    class InvalidSignatureError(Exception):
        """A webhook delivery doesn't carry a valid Stripe signature."""

    class CheckoutInProgressError(Exception):
        """A Checkout for the same customer is being started at this very moment."""

    class NotConfiguredError(Exception):
        """Something asked Stripe for anything while `COMMERCE` is `noop`."""

    class PortalLoginNotConfiguredError(Exception):
        """The customer portal's login page was asked for, and its address isn't set."""

    @property
    @abc.abstractmethod
    def origin(self) -> StripeOrigin:
        """Where this deployment is, which is what it stamps on what it makes.

        What it reads back carries its own stamp, and commerce leaves alone what
        was stamped by another deployment. Raises `NotConfiguredError` while
        `COMMERCE` is `noop`.
        """

    @property
    @abc.abstractmethod
    def portal_login_url(self) -> URL | None:
        """Where Stripe lets anyone log in to the portal with just their email.

        It is how a self-hosted buyer, who has no account here, reaches their
        subscription. None where it isn't set, and while `COMMERCE` is `noop`.
        """

    @abc.abstractmethod
    def construct_event(
        self, payload: bytes, signature_header: str | None
    ) -> StripeWebhookEvent | None:
        """Check the signature of a webhook delivery, and read the event in it.

        Raises `InvalidSignatureError` for a body that isn't signed with the
        endpoint's secret, or is too old. Returns None for a genuine event of a
        type commerce doesn't act on.
        """

    @abc.abstractmethod
    async def retrieve_subscription(
        self, subscription_id: StripeSubscriptionId
    ) -> StripeSubscriptionSnapshot:
        """The subscription as Stripe has it now."""

    @abc.abstractmethod
    async def retrieve_customer(
        self, customer_id: StripeCustomerId
    ) -> StripeCustomerSnapshot:
        """The customer as Stripe has it now."""

    @abc.abstractmethod
    async def list_open_subscription_ids(
        self, customer_id: StripeCustomerId | None = None
    ) -> list[StripeSubscriptionId]:
        """The subscriptions that are not canceled, which are the ones that can change.

        All of them, or only those of one customer.
        """

    @abc.abstractmethod
    async def list_paid_invoices(
        self, subscription_id: StripeSubscriptionId
    ) -> list[StripeInvoiceSnapshot]:
        """The paid invoices of a subscription that bought time, newest first.

        An invoice with nothing but prorations on it, which bought no time of its
        own, is left out.
        """

    @abc.abstractmethod
    async def find_fully_refunded_invoice(
        self, charge_id: StripeChargeId
    ) -> StripeInvoiceId | None:
        """The invoice a charge paid, if the charge has been refunded in full.

        None for a charge that was refunded in part, since what was paid for
        was not given back, and for one that paid nothing we sold.
        """

    @abc.abstractmethod
    async def retrieve_invoice_page_url(
        self, invoice_id: StripeInvoiceId
    ) -> URL | None:
        """Where Stripe shows an invoice to whoever paid it, with no signing in.

        The address expires, so it is asked for when it is needed. None for an
        invoice that has no page, such as one that was never finalized.
        """

    @abc.abstractmethod
    async def create_customer(
        self,
        email: EmailAddress,
        name: str,
        user_ref_id: EntityId,
        test_clock_id: str | None = None,
    ) -> StripeCustomerId:
        """Make a customer for a user, with a note of whose they are and of where.

        A customer made on a test clock, which only the sandbox has, lives in the
        time of that clock: what it subscribes to renews as the clock is moved
        forward, which is how a test sees a month go by. Only tests pass one.
        """

    @abc.abstractmethod
    async def stamp_customer(self, customer_id: StripeCustomerId) -> None:
        """Note on a customer where this deployment is, as the ones we make have.

        For a customer that Checkout made, which has no metadata of its own. What
        else is in its metadata is kept.
        """

    @abc.abstractmethod
    async def stamp_subscription(self, subscription_id: StripeSubscriptionId) -> None:
        """Note on a subscription where this deployment is, as the ones we make have.

        What else is in its metadata is kept.
        """

    @abc.abstractmethod
    async def stamp_invoice(self, invoice_id: StripeInvoiceId) -> None:
        """Note on an invoice where this deployment is, as the subscription's is.

        Stripe makes the invoices of a subscription, and doesn't copy the
        subscription's metadata onto them. What else is in the invoice's
        metadata is kept.
        """

    @abc.abstractmethod
    async def expire_open_checkout_sessions(
        self, customer_id: StripeCustomerId
    ) -> StripeCheckoutSessionId | None:
        """End the Checkouts a customer still has open, so none can be paid any more.

        Says which Checkout was the customer's latest, ended or not, which is
        what `create_checkout_session` asks for. None if they never had one.
        """

    @abc.abstractmethod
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
        """Start a Checkout for a subscription to a price, and say where it is.

        The subscription it makes carries who it is for, what price it is of and
        where it was made, in its metadata, and so does the session.

        Requests made at the same moment, which saw the same previous session,
        get one Checkout between them: the same one when they ask for the same
        thing, and `CheckoutInProgressError` for the others.
        """

    @abc.abstractmethod
    async def create_self_hosted_checkout_session(
        self,
        licensee_name: LicenseeName,
        success_url: SystemUrl,
        cancel_url: SystemUrl,
    ) -> URL:
        """Start a Checkout for a self-hosted license, and say where it is.

        The buyer has no account, so there is no customer yet: Checkout asks for
        their email and makes one. The subscription it makes carries the name the
        license is for and where it was made, in its metadata, and so does the
        session. The success URL is sent back to with `session_id` added to it,
        which is how the success page finds the session.
        """

    @abc.abstractmethod
    async def retrieve_checkout_session(
        self, session_id: StripeCheckoutSessionId
    ) -> StripeCheckoutSessionSnapshot | None:
        """The Checkout session as Stripe has it now, or None if there is none."""

    @abc.abstractmethod
    async def create_portal_session(
        self, customer_id: StripeCustomerId, return_url: SystemUrl
    ) -> URL:
        """Open the customer portal for a customer, and say where it is."""

    @abc.abstractmethod
    async def cancel_subscription(self, subscription_id: StripeSubscriptionId) -> None:
        """End a subscription now. One that is already over is left as it is."""
