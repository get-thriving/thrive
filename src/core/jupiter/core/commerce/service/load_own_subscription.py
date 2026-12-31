"""Find a subscription of the user, and no one else's."""

from jupiter.core.commerce.sub.customer.root import CustomerRepository
from jupiter.core.commerce.sub.subscription.root import (
    Subscription,
    SubscriptionNotFoundError,
)
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import DomainUnitOfWork


class LoadOwnSubscriptionService:
    """Loads a subscription that belongs to the user who asks.

    Whoever else's it is, and whether it exists at all, the answer is the same
    "not found", so that nobody can tell the subscriptions of others apart.
    """

    async def do_it(
        self, uow: DomainUnitOfWork, user: User, ref_id: EntityId
    ) -> Subscription:
        """The subscription, if it is the user's."""
        not_found = SubscriptionNotFoundError(
            f"Subscription with id {ref_id} not found"
        )
        customer = await uow.get(CustomerRepository).find_by_user_ref_id(user.ref_id)
        if customer is None:
            raise not_found
        try:
            subscription = await uow.get_for(Subscription).load_by_id(ref_id)
        except SubscriptionNotFoundError:
            raise not_found from None
        if subscription.customer_ref_id != customer.ref_id:
            raise not_found
        return subscription
