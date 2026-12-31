"""The Stripe client that talks to Stripe."""

import time
from typing import Final, assert_never, cast

import stripe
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
from jupiter.core.commerce.sub.stripe_event.stripe_event_id import StripeEventId
from jupiter.core.commerce.sub.stripe_event.stripe_event_type import StripeEventType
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
from jupiter.core.commerce.sub.subscription.subscription_status import (
    SubscriptionStatus,
)
from jupiter.core.common.email_address import (
    EmailAddress,
    EmailAddressDatabaseDecoder,
)
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.common.url import URL
from jupiter.core.env import Env
from jupiter.core.instance import Instance
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.universe import Universe
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.errors import InputValidationError
from stripe.params import CustomerCreateParams

# How old a delivery can be and still be believed, in seconds. Stripe's default.
_SIGNATURE_TOLERANCE_SECONDS: Final[int] = 300

# What the metadata of a subscription calls the name a license is made out to.
LICENSEE_NAME_METADATA_KEY: Final[str] = "licensee_name"
# What its metadata calls the customer (the Thrive one) it is for, and the price.
CUSTOMER_REF_ID_METADATA_KEY: Final[str] = "customer_ref_id"
PRICE_LOOKUP_KEY_METADATA_KEY: Final[str] = "price_lookup_key"
# What the metadata of a customer calls the user they are.
USER_REF_ID_METADATA_KEY: Final[str] = "user_ref_id"

# What the metadata of a customer, a subscription and a Checkout session calls
# where they were made. All three are written together, and read together.
INSTANCE_METADATA_KEY: Final[str] = "thrive_instance"
ENV_METADATA_KEY: Final[str] = "thrive_env"
UNIVERSE_METADATA_KEY: Final[str] = "thrive_universe"

# For how long requests to start a Checkout share an idempotency key. Stripe
# replays what it answered to a key for a day, failures included, so the key
# moves on, so that a failure does not keep someone from paying for that long.
_CHECKOUT_KEY_WINDOW_SECONDS: Final[int] = 600

# How many a page of a listing asks for, which is the most Stripe gives.
_PAGE_SIZE: Final[int] = 100


class StripeStripeClient(StripeClient):
    """A Stripe client backed by Stripe's Python SDK, on the pinned API version."""

    def __init__(
        self,
        *,
        api_key: str,
        webhook_secret: str | None,
        origin: StripeOrigin,
        managed_payments: bool,
        portal_login_url: URL | None,
    ) -> None:
        """Constructor.

        The crons have no webhook secret, as nothing is pushed to them.
        `managed_payments` makes Stripe the merchant of record of what Checkout
        sells, which has to be activated on the Stripe account first.
        `portal_login_url` is the portal's login page, which self-hosted buyers
        are sent to.
        """
        self._webhook_secret = webhook_secret
        self._portal_login_url = portal_login_url
        self._origin = origin
        self._managed_payments = managed_payments
        self._client = stripe.StripeClient(
            api_key, stripe_version=StripeClient.API_VERSION
        )

    @property
    def origin(self) -> StripeOrigin:
        """Where this deployment is, which is what it stamps on what it makes."""
        return self._origin

    @property
    def portal_login_url(self) -> URL | None:
        """Where Stripe lets anyone log in to the portal with just their email."""
        return self._portal_login_url

    def construct_event(
        self, payload: bytes, signature_header: str | None
    ) -> StripeWebhookEvent | None:
        """Check the signature of a webhook delivery, and read the event in it."""
        if self._webhook_secret is None:
            raise StripeClient.NotConfiguredError("There is no webhook secret")
        try:
            event = self._client.construct_event(
                payload,
                signature_header,
                self._webhook_secret,
                tolerance=_SIGNATURE_TOLERANCE_SECONDS,
            )
        except (stripe.SignatureVerificationError, ValueError) as err:
            # A body that isn't JSON fails here too, and is as unwelcome.
            raise StripeClient.InvalidSignatureError(str(err)) from err
        return _webhook_event_from(
            str(event.id), str(event.type), event.data.object.to_dict()
        )

    async def retrieve_subscription(
        self, subscription_id: StripeSubscriptionId
    ) -> StripeSubscriptionSnapshot:
        """The subscription as Stripe has it now."""
        subscription = await self._client.v1.subscriptions.retrieve_async(
            str(subscription_id)
        )
        return _subscription_snapshot_from(subscription.to_dict())

    async def retrieve_customer(
        self, customer_id: StripeCustomerId
    ) -> StripeCustomerSnapshot:
        """The customer as Stripe has it now."""
        customer = await self._client.v1.customers.retrieve_async(str(customer_id))
        return _customer_snapshot_from(customer.to_dict())

    async def list_open_subscription_ids(
        self, customer_id: StripeCustomerId | None = None
    ) -> list[StripeSubscriptionId]:
        """The subscriptions that are not canceled, which are the ones that can change."""
        ids: list[StripeSubscriptionId] = []
        starting_after: str | None = None
        while True:
            params: dict[str, object] = {"limit": _PAGE_SIZE}
            if customer_id is not None:
                params["customer"] = str(customer_id)
            if starting_after is not None:
                params["starting_after"] = starting_after
            # Without a status, a listing leaves out the canceled ones.
            page = await self._client.v1.subscriptions.list_async(params=params)  # type: ignore[arg-type]
            for subscription in page.data:
                ids.append(StripeSubscriptionId(str(subscription.id)))
            if not page.has_more or len(page.data) == 0:
                return ids
            starting_after = str(page.data[-1].id)

    async def list_paid_invoices(
        self, subscription_id: StripeSubscriptionId
    ) -> list[StripeInvoiceSnapshot]:
        """The paid invoices of a subscription that bought time, newest first."""
        page = await self._client.v1.invoices.list_async(
            params={
                "subscription": str(subscription_id),
                "status": "paid",
                "limit": _PAGE_SIZE,
            }
        )
        snapshots: list[StripeInvoiceSnapshot] = []
        for invoice in page.data:
            snapshot = _invoice_snapshot_from(subscription_id, invoice.to_dict())
            if snapshot is not None:
                snapshots.append(snapshot)
        return snapshots

    async def find_fully_refunded_invoice(
        self, charge_id: StripeChargeId
    ) -> StripeInvoiceId | None:
        """The invoice a charge paid, if the charge has been refunded in full."""
        charge = _as_dict(
            (await self._client.v1.charges.retrieve_async(str(charge_id))).to_dict()
        )
        # `refunded` is only true when all of it was given back.
        if charge.get("refunded") is not True:
            return None
        payment_intent_id = _id_of(charge.get("payment_intent"))
        if payment_intent_id is None:
            return None
        payments = await self._client.v1.invoice_payments.list_async(
            params={
                "payment": {
                    "type": "payment_intent",
                    "payment_intent": payment_intent_id,
                },
                "limit": 1,
            }
        )
        for payment in payments.data:
            invoice_id = _id_of(_as_dict(payment.to_dict()).get("invoice"))
            if invoice_id is not None:
                return StripeInvoiceId(invoice_id)
        return None

    async def retrieve_invoice_page_url(
        self, invoice_id: StripeInvoiceId
    ) -> URL | None:
        """Where Stripe shows an invoice to whoever paid it, with no signing in."""
        invoice = await self._client.v1.invoices.retrieve_async(str(invoice_id))
        url = _as_dict(invoice.to_dict()).get("hosted_invoice_url")
        return None if url is None else URL(str(url))

    async def create_customer(
        self,
        email: EmailAddress,
        name: str,
        user_ref_id: EntityId,
        test_clock_id: str | None = None,
    ) -> StripeCustomerId:
        """Make a customer for a user, with a note of whose they are."""
        params: CustomerCreateParams = {
            "email": str(email),
            "name": name,
            "metadata": {
                USER_REF_ID_METADATA_KEY: str(user_ref_id),
                **_origin_metadata(self._origin),
            },
        }
        if test_clock_id is not None:
            params["test_clock"] = test_clock_id
        customer = await self._client.v1.customers.create_async(params=params)
        return StripeCustomerId(str(customer.id))

    async def expire_open_checkout_sessions(
        self, customer_id: StripeCustomerId
    ) -> StripeCheckoutSessionId | None:
        """End the Checkouts a customer still has open, so none can be paid any more."""
        # Newest first. A session is open for a day at most, so one page has them.
        page = await self._client.v1.checkout.sessions.list_async(
            params={"customer": str(customer_id), "limit": _PAGE_SIZE}
        )
        for session in page.data:
            if session.status == "open":
                await self._expire_checkout_session(str(session.id))
        if len(page.data) == 0:
            return None
        return StripeCheckoutSessionId(str(page.data[0].id))

    async def _expire_checkout_session(self, session_id: str) -> None:
        try:
            await self._client.v1.checkout.sessions.expire_async(session_id)
        except stripe.InvalidRequestError:
            # It was paid, or ran out, between looking and ending it.
            session = await self._client.v1.checkout.sessions.retrieve_async(session_id)
            if session.status == "open":
                raise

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
        """Start a Checkout for a subscription to a price, and say where it is."""
        price_id = await self._active_price_id(price_lookup_key)
        origin_metadata = _origin_metadata(self._origin)
        metadata = {
            CUSTOMER_REF_ID_METADATA_KEY: str(customer_ref_id),
            PRICE_LOOKUP_KEY_METADATA_KEY: price_lookup_key.value,
            **origin_metadata,
        }
        if licensee_name is not None:
            metadata[LICENSEE_NAME_METADATA_KEY] = str(licensee_name)
        params: dict[str, object] = {
            "mode": "subscription",
            "customer": str(customer_id),
            "line_items": [{"price": price_id, "quantity": 1}],
            "success_url": str(success_url),
            "cancel_url": str(cancel_url),
            "metadata": origin_metadata,
            "subscription_data": {"metadata": metadata},
        }
        if self._managed_payments:
            # Stripe is then the seller: it works out, collects and remits the
            # tax, and sends the receipts. What it takes away from a session
            # (automatic tax, tax ids, payment method types) is not set above.
            params["managed_payments"] = {"enabled": True}
        # What was asked for is left out of the key on purpose: a request for
        # something else at the same moment is then refused by Stripe, rather
        # than becoming a second Checkout.
        idempotency_key = "-".join(
            [
                "checkout",
                str(customer_id),
                "first" if previous_session_id is None else str(previous_session_id),
                str(int(time.time()) // _CHECKOUT_KEY_WINDOW_SECONDS),
            ]
        )
        try:
            session = await self._client.v1.checkout.sessions.create_async(
                params=params,  # type: ignore[arg-type]
                options={"idempotency_key": idempotency_key},
            )
        except stripe.IdempotencyError as err:
            raise StripeClient.CheckoutInProgressError(str(err)) from err
        except stripe.APIError as err:
            # Stripe's answer to a key whose first request is still running.
            if err.http_status == 409:
                raise StripeClient.CheckoutInProgressError(str(err)) from err
            raise
        if session.url is None:
            raise RuntimeError("Stripe made a Checkout Session with no URL")
        return URL(str(session.url))

    async def create_self_hosted_checkout_session(
        self,
        licensee_name: LicenseeName,
        success_url: SystemUrl,
        cancel_url: SystemUrl,
    ) -> URL:
        """Start a Checkout for a self-hosted license, and say where it is."""
        price_lookup_key = PriceLookupKey.SELFHOSTED_YEARLY
        price_id = await self._active_price_id(price_lookup_key)
        origin_metadata = _origin_metadata(self._origin)
        params: dict[str, object] = {
            "mode": "subscription",
            "line_items": [{"price": price_id, "quantity": 1}],
            "success_url": _with_session_id(success_url),
            "cancel_url": str(cancel_url),
            "metadata": {
                PRICE_LOOKUP_KEY_METADATA_KEY: price_lookup_key.value,
                **origin_metadata,
            },
            "subscription_data": {
                "metadata": {
                    PRICE_LOOKUP_KEY_METADATA_KEY: price_lookup_key.value,
                    LICENSEE_NAME_METADATA_KEY: str(licensee_name),
                    **origin_metadata,
                }
            },
        }
        if self._managed_payments:
            params["managed_payments"] = {"enabled": True}
        # No idempotency key: nobody has paid until a session is completed, and
        # someone may well buy for two instances, so two sessions are fine.
        session = await self._client.v1.checkout.sessions.create_async(
            params=params  # type: ignore[arg-type]
        )
        if session.url is None:
            raise RuntimeError("Stripe made a Checkout Session with no URL")
        return URL(str(session.url))

    async def retrieve_checkout_session(
        self, session_id: StripeCheckoutSessionId
    ) -> StripeCheckoutSessionSnapshot | None:
        """The Checkout session as Stripe has it now, or None if there is none."""
        try:
            session = await self._client.v1.checkout.sessions.retrieve_async(
                str(session_id)
            )
        except stripe.InvalidRequestError as err:
            if err.code == "resource_missing":
                return None
            raise
        body = _as_dict(session.to_dict())
        metadata = _as_dict(body.get("metadata"))
        subscription_id = _id_of(body.get("subscription"))
        return StripeCheckoutSessionSnapshot(
            session_id=session_id,
            is_paid=body.get("status") == "complete"
            and body.get("payment_status") in ("paid", "no_payment_required"),
            subscription_id=(
                None
                if subscription_id is None
                else StripeSubscriptionId(subscription_id)
            ),
            price_lookup_key=_catalog_lookup_key_of(
                metadata.get(PRICE_LOOKUP_KEY_METADATA_KEY)
            ),
            origin=_origin_of(metadata),
        )

    async def _active_price_id(self, price_lookup_key: PriceLookupKey) -> str:
        """The id Stripe has for the active price with this lookup key."""
        prices = await self._client.v1.prices.list_async(
            params={"lookup_keys": [price_lookup_key.value], "active": True, "limit": 1}
        )
        if len(prices.data) == 0:
            raise RuntimeError(
                f"Stripe has no price with the lookup key {price_lookup_key.value}: "
                "has the catalog been applied with Terraform?"
            )
        return str(prices.data[0].id)

    async def create_portal_session(
        self, customer_id: StripeCustomerId, return_url: SystemUrl
    ) -> URL:
        """Open the customer portal for a customer, and say where it is."""
        session = await self._client.v1.billing_portal.sessions.create_async(
            params={"customer": str(customer_id), "return_url": str(return_url)}
        )
        return URL(str(session.url))

    async def stamp_customer(self, customer_id: StripeCustomerId) -> None:
        """Note on a customer where this deployment is."""
        await self._client.v1.customers.update_async(
            str(customer_id), params={"metadata": _origin_metadata(self._origin)}
        )

    async def stamp_subscription(self, subscription_id: StripeSubscriptionId) -> None:
        """Note on a subscription where this deployment is."""
        await self._client.v1.subscriptions.update_async(
            str(subscription_id), params={"metadata": _origin_metadata(self._origin)}
        )

    async def stamp_invoice(self, invoice_id: StripeInvoiceId) -> None:
        """Note on an invoice where this deployment is."""
        await self._client.v1.invoices.update_async(
            str(invoice_id), params={"metadata": _origin_metadata(self._origin)}
        )

    async def cancel_subscription(self, subscription_id: StripeSubscriptionId) -> None:
        """End a subscription now. One that is already over is left as it is."""
        try:
            subscription = await self._client.v1.subscriptions.retrieve_async(
                str(subscription_id)
            )
            if subscription.status == "canceled":
                return
            await self._client.v1.subscriptions.cancel_async(str(subscription_id))
        except stripe.InvalidRequestError as err:
            # It went away between looking and cancelling.
            if err.code == "resource_missing":
                return
            raise


def _webhook_event_from(
    event_id: str, event_type: str, data_object: object
) -> StripeWebhookEvent | None:
    """What commerce needs of an event, or None for a type it doesn't act on."""
    try:
        the_type = StripeEventType(event_type)
    except ValueError:
        return None
    body = _as_dict(data_object)
    subscription_id: str | None = None
    invoice_id: str | None = None
    charge_id: str | None = None
    match the_type:
        case (
            StripeEventType.CUSTOMER_SUBSCRIPTION_UPDATED
            | StripeEventType.CUSTOMER_SUBSCRIPTION_DELETED
        ):
            subscription_id = _id_of(body.get("id"))
        case StripeEventType.INVOICE_PAID:
            invoice_id = _id_of(body.get("id"))
            parent = _as_dict(body.get("parent"))
            details = _as_dict(parent.get("subscription_details"))
            subscription_id = _id_of(details.get("subscription"))
        case StripeEventType.CHECKOUT_SESSION_COMPLETED:
            subscription_id = _id_of(body.get("subscription"))
        case StripeEventType.CHARGE_REFUNDED:
            # A charge doesn't name its invoice on this API version, so the invoice
            # is not set. Whoever acts on it looks it up.
            charge_id = _id_of(body.get("id"))
        case _:
            assert_never(the_type)
    return StripeWebhookEvent(
        event_id=StripeEventId(event_id),
        event_type=the_type,
        subscription_id=(
            None if subscription_id is None else StripeSubscriptionId(subscription_id)
        ),
        invoice_id=None if invoice_id is None else StripeInvoiceId(invoice_id),
        charge_id=None if charge_id is None else StripeChargeId(charge_id),
    )


def _subscription_snapshot_from(
    subscription_object: object,
) -> StripeSubscriptionSnapshot:
    """A Stripe subscription, as the values commerce works with.

    A subscription that is set to end is one with `cancel_at_period_end`, and also
    one with a `cancel_at` date: that is what the customer portal sets when the
    customer cancels, and it leaves `cancel_at_period_end` false.
    """
    subscription = _as_dict(subscription_object)
    items = _as_list(_as_dict(subscription.get("items")).get("data"))
    if len(items) != 1:
        raise ValueError(
            f"Subscription {subscription.get('id')} has {len(items)} items, "
            "expected one"
        )
    item = _as_dict(items[0])
    return StripeSubscriptionSnapshot(
        subscription_id=StripeSubscriptionId(str(subscription["id"])),
        customer_id=StripeCustomerId(_id_of(subscription.get("customer")) or ""),
        status=SubscriptionStatus(str(subscription["status"])),
        price_lookup_key=_catalog_lookup_key_of(
            _as_dict(item.get("price")).get("lookup_key")
        ),
        current_period_end=Timestamp.from_unix_timestamp(
            int(cast(int, item["current_period_end"]))
        ),
        cancel_at_period_end=bool(subscription["cancel_at_period_end"])
        or subscription.get("cancel_at") is not None,
        licensee_name=_licensee_name_of(
            _as_dict(subscription.get("metadata")).get(LICENSEE_NAME_METADATA_KEY)
        ),
        origin=_origin_of(_as_dict(subscription.get("metadata"))),
    )


def _invoice_snapshot_from(
    subscription_id: StripeSubscriptionId, invoice_object: object
) -> StripeInvoiceSnapshot | None:
    """A paid invoice, as the period it bought, or None if it bought none.

    The time it bought is that of its subscription lines, and of the proration
    lines that charge for time to come. Changing from the monthly plan to the
    yearly one starts a new billing period at once, and the invoice for it has
    nothing but prorations on it: the credit for what was left of the old plan
    (which bought nothing), and the charge for the whole of the new period. A
    proration that is a credit is never time that was bought.
    """
    invoice = _as_dict(invoice_object)
    starts: list[int] = []
    ends: list[int] = []
    for line_object in _as_list(_as_dict(invoice.get("lines")).get("data")):
        line = _as_dict(line_object)
        details = _as_dict(
            _as_dict(line.get("parent")).get("subscription_item_details")
        )
        if len(details) == 0:
            continue
        # A credit for the unused time of a plan that was left is no time bought.
        if details.get("proration") is True and int(cast(int, line["amount"])) <= 0:
            continue
        period = _as_dict(line.get("period"))
        starts.append(int(cast(int, period["start"])))
        ends.append(int(cast(int, period["end"])))
    if len(starts) == 0 or min(starts) >= max(ends):
        return None
    return StripeInvoiceSnapshot(
        invoice_id=StripeInvoiceId(str(invoice["id"])),
        subscription_id=subscription_id,
        period_start=Timestamp.from_unix_timestamp(min(starts)),
        period_end=Timestamp.from_unix_timestamp(max(ends)),
        origin=_origin_of(_as_dict(invoice.get("metadata"))),
    )


def _customer_snapshot_from(customer_object: object) -> StripeCustomerSnapshot:
    """A Stripe customer, as the values commerce works with."""
    customer = _as_dict(customer_object)
    name = customer.get("name")
    return StripeCustomerSnapshot(
        customer_id=StripeCustomerId(str(customer["id"])),
        email=_email_of(customer.get("email")),
        name=None if name is None else str(name),
        origin=_origin_of(_as_dict(customer.get("metadata"))),
    )


def _with_session_id(success_url: SystemUrl) -> str:
    """The success URL with the id of the session added, for Stripe to fill in."""
    url = str(success_url)
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}session_id={{CHECKOUT_SESSION_ID}}"


def _origin_metadata(origin: StripeOrigin) -> dict[str, str]:
    """The note of where something was made, as Stripe's metadata holds it."""
    return {
        INSTANCE_METADATA_KEY: str(origin.instance),
        ENV_METADATA_KEY: str(origin.env),
        UNIVERSE_METADATA_KEY: str(origin.universe),
    }


def _origin_of(metadata: dict[str, object]) -> StripeOrigin | None:
    """Where something was made, or None if it carries no complete note of it.

    A note with some of the three missing, or that isn't a real one, is not
    taken for a note of ours: it is read as no note at all.
    """
    try:
        raw_instance = metadata.get(INSTANCE_METADATA_KEY)
        raw_env = metadata.get(ENV_METADATA_KEY)
        raw_universe = metadata.get(UNIVERSE_METADATA_KEY)
        if raw_instance is None or raw_env is None or raw_universe is None:
            return None
        return StripeOrigin(
            instance=Instance(str(raw_instance)),
            env=Env(str(raw_env)),
            universe=Universe(str(raw_universe)),
        )
    except (InputValidationError, ValueError):
        return None


def _catalog_lookup_key_of(raw: object) -> PriceLookupKey | None:
    """The catalog price with this lookup key, or None if it isn't one of ours."""
    if raw is None:
        return None
    try:
        return PriceLookupKey(str(raw))
    except ValueError:
        return None


def _email_of(raw: object) -> EmailAddress | None:
    """An email Stripe has, or None if there is none we can read."""
    if raw is None:
        return None
    try:
        # The decoder is what validates and normalizes an address.
        return EmailAddressDatabaseDecoder().from_raw_str(str(raw))
    except InputValidationError:
        return None


def _licensee_name_of(raw: object) -> LicenseeName | None:
    """The name a license is made out to, if the subscription says one."""
    if raw is None or str(raw).strip() == "":
        return None
    try:
        return LicenseeName(str(raw).strip())
    except InputValidationError:
        return None


def _as_dict(value: object) -> dict[str, object]:
    """A JSON object as a dict, or an empty one if it isn't there."""
    return cast(dict[str, object], value) if isinstance(value, dict) else {}


def _as_list(value: object) -> list[object]:
    """A JSON array as a list, or an empty one if it isn't there."""
    return cast(list[object], value) if isinstance(value, list) else []


def _id_of(expandable: object) -> str | None:
    """The id of something Stripe sends as an id, or expanded."""
    if expandable is None:
        return None
    if isinstance(expandable, str):
        return expandable
    inner = _as_dict(expandable).get("id")
    return None if inner is None else str(inner)
