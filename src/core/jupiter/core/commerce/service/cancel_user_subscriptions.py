"""End the subscriptions of a user whose account was closed."""

import logging

from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.sub.customer.root import CustomerRepository
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import DomainStorageEngine

LOGGER = logging.getLogger(__name__)


class CancelUserSubscriptionsService:
    """Cancel, now, every subscription that the user pays for.

    Closing an account has to stop the billing: nobody should keep paying for an
    account they closed. It asks Stripe what the customer has open, and not the
    mirror, because the mirror hears of a new subscription a moment after it is
    made, and a user could close their account in that moment.

    Cancelling what is already canceled does nothing, so this is safe to run
    again, which is what the daily clean-up does for accounts closed recently. A
    user who never bought anything has no customer, and Stripe is not asked at
    all, which is also why a deployment with `COMMERCE=noop` never needs it.
    """

    def __init__(
        self, domain_storage_engine: DomainStorageEngine, stripe_client: StripeClient
    ) -> None:
        """Constructor."""
        self._domain_storage_engine = domain_storage_engine
        self._stripe_client = stripe_client

    async def do_it(self, user_ref_id: EntityId) -> int:
        """Cancel what the user pays for, and say how many subscriptions that was."""
        async with self._domain_storage_engine.get_unit_of_work() as uow:
            customer = await uow.get(CustomerRepository).find_by_user_ref_id(
                user_ref_id
            )
        if customer is None:
            return 0

        subscription_ids = await self._stripe_client.list_open_subscription_ids(
            customer.stripe_customer_id
        )
        for subscription_id in subscription_ids:
            await self._stripe_client.cancel_subscription(subscription_id)
            LOGGER.info(
                "Canceled subscription %s of the closed account of user %s",
                subscription_id,
                user_ref_id,
            )
        return len(subscription_ids)
