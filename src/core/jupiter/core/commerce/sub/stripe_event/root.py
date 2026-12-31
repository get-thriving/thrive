"""An event of Stripe that was already processed."""

import abc

from jupiter.core.commerce.sub.stripe_event.stripe_event_id import StripeEventId
from jupiter.core.commerce.sub.stripe_event.stripe_event_type import StripeEventType
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    LeafSupportEntity,
    ParentLink,
    create_entity_action,
    entity,
)
from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.storage.repository import (
    EntityAlreadyExistsError,
    EntityNotFoundError,
    LeafEntityRepository,
)


@entity("CommerceDomain")
@only_in_realm(DatabaseRealm)
class StripeEvent(LeafSupportEntity):
    """An event of Stripe that was processed, so that a redelivery does nothing.

    Stripe delivers an event at least once, and sometimes several times.
    """

    commerce_domain: ParentLink
    stripe_event_id: StripeEventId
    event_type: StripeEventType
    processed_at: Timestamp

    @staticmethod
    @create_entity_action
    def new_stripe_event(
        ctx: DomainContext,
        commerce_domain_ref_id: EntityId,
        stripe_event_id: StripeEventId,
        event_type: StripeEventType,
    ) -> "StripeEvent":
        """Note that an event was processed."""
        return StripeEvent._create(
            ctx,
            name=EntityName(f"Event {stripe_event_id}"),
            commerce_domain=ParentLink(commerce_domain_ref_id),
            stripe_event_id=stripe_event_id,
            event_type=event_type,
            processed_at=ctx.action_timestamp,
        )


class StripeEventNotFoundError(EntityNotFoundError):
    """Error raised when a Stripe event is not found."""


class StripeEventAlreadyExistsError(EntityAlreadyExistsError):
    """Error raised when a Stripe event already exists."""


class StripeEventRepository(LeafEntityRepository[StripeEvent], abc.ABC):
    """A repository for the Stripe events that were processed."""

    @abc.abstractmethod
    async def find_by_stripe_event_id(
        self, stripe_event_id: StripeEventId
    ) -> StripeEvent | None:
        """The processed event with this id, if there is one."""
