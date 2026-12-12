"""A subscription, as Stripe has it."""

import abc

from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.core.commerce.sub.subscription.subscription_status import (
    SubscriptionStatus,
)
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.licensee_name import LicenseeName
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
class Subscription(LeafSupportEntity):
    """A mirror of a Stripe subscription.

    Stripe owns it. This holds what the rest of commerce needs to look at, and
    can be rebuilt from Stripe at any time: `refresh` is the only way it
    changes, and it takes what Stripe says as it is.
    """

    commerce_domain: ParentLink
    customer_ref_id: EntityId
    stripe_subscription_id: StripeSubscriptionId
    channel: LicenseChannel
    price_lookup_key: PriceLookupKey
    status: SubscriptionStatus
    current_period_end: Timestamp
    cancel_at_period_end: bool
    licensee_name: LicenseeName | None
    last_synced_at: Timestamp

    @staticmethod
    @create_entity_action
    def new_subscription(
        ctx: DomainContext,
        commerce_domain_ref_id: EntityId,
        customer_ref_id: EntityId,
        stripe_subscription_id: StripeSubscriptionId,
        channel: LicenseChannel,
        price_lookup_key: PriceLookupKey,
        status: SubscriptionStatus,
        current_period_end: Timestamp,
        cancel_at_period_end: bool,
        licensee_name: LicenseeName | None,
    ) -> "Subscription":
        """Create the mirror of a Stripe subscription."""
        return Subscription._create(
            ctx,
            name=EntityName(f"Subscription {stripe_subscription_id}"),
            commerce_domain=ParentLink(commerce_domain_ref_id),
            customer_ref_id=customer_ref_id,
            stripe_subscription_id=stripe_subscription_id,
            channel=channel,
            price_lookup_key=price_lookup_key,
            status=status,
            current_period_end=current_period_end,
            cancel_at_period_end=cancel_at_period_end,
            licensee_name=licensee_name,
            last_synced_at=ctx.action_timestamp,
        )

    @update_entity_action
    def refresh(
        self,
        ctx: DomainContext,
        channel: LicenseChannel,
        price_lookup_key: PriceLookupKey,
        status: SubscriptionStatus,
        current_period_end: Timestamp,
        cancel_at_period_end: bool,
        licensee_name: LicenseeName | None,
    ) -> "Subscription":
        """Take what Stripe says of the subscription."""
        return self._new_version(
            ctx,
            channel=channel,
            price_lookup_key=price_lookup_key,
            status=status,
            current_period_end=current_period_end,
            cancel_at_period_end=cancel_at_period_end,
            licensee_name=licensee_name,
            last_synced_at=ctx.action_timestamp,
        )


class SubscriptionNotFoundError(EntityNotFoundError):
    """Error raised when a subscription is not found."""


class SubscriptionAlreadyExistsError(EntityAlreadyExistsError):
    """Error raised when a subscription already exists."""


class SubscriptionRepository(LeafEntityRepository[Subscription], abc.ABC):
    """A repository for subscriptions."""

    @abc.abstractmethod
    async def find_by_stripe_subscription_id(
        self, stripe_subscription_id: StripeSubscriptionId
    ) -> Subscription | None:
        """The subscription with this id in Stripe, if there is one."""

    @abc.abstractmethod
    async def find_all_for_customer(
        self, customer_ref_id: EntityId
    ) -> list[Subscription]:
        """The subscriptions of a customer, newest first."""
