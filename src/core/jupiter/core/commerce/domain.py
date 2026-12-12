"""The commerce domain root entity."""

import abc

from jupiter.core.commerce.sub.customer.root import Customer
from jupiter.core.commerce.sub.issued_license.root import IssuedLicense
from jupiter.core.commerce.sub.stripe_event.root import StripeEvent
from jupiter.core.commerce.sub.subscription.root import Subscription
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    ContainsMany,
    IsRefId,
    RootEntity,
    create_entity_action,
    entity,
)
from jupiter.framework.storage.repository import (
    EntityNotFoundError,
    RootEntityRepository,
)

THE_COMMERCE_DOMAIN_REF_ID = EntityId("1")


@entity
class CommerceDomain(RootEntity):
    """The singleton commerce domain: what has been sold, through Stripe.

    It sits above users and workspaces, because a self-hosted buyer has neither
    (ADR 0024). Stripe owns this state and Thrive mirrors it, so the customers,
    their subscriptions and the licenses commerce signed for them all sit here,
    along with the events that were already processed.
    """

    customers = ContainsMany(Customer, commerce_domain_ref_id=IsRefId())
    subscriptions = ContainsMany(Subscription, commerce_domain_ref_id=IsRefId())
    issued_licenses = ContainsMany(IssuedLicense, commerce_domain_ref_id=IsRefId())
    stripe_events = ContainsMany(StripeEvent, commerce_domain_ref_id=IsRefId())

    @staticmethod
    @create_entity_action
    def new_commerce_domain(ctx: DomainContext) -> "CommerceDomain":
        """Create the commerce domain singleton."""
        raise RuntimeError("CommerceDomain singleton should never be created directly")


class CommerceDomainNotFoundError(EntityNotFoundError):
    """Error raised when the commerce domain is not found."""


class CommerceDomainRepository(RootEntityRepository[CommerceDomain], abc.ABC):
    """Repository for the commerce domain singleton."""

    @abc.abstractmethod
    async def load_the_commerce_domain(self) -> CommerceDomain:
        """Load the singleton commerce domain."""
