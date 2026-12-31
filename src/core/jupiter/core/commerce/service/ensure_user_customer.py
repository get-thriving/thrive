"""Make sure a user is a customer, in Stripe and in the mirror."""

import logging

from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.sub.customer.root import (
    Customer,
    CustomerAlreadyExistsError,
    CustomerRepository,
)
from jupiter.core.users.root import User
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainStorageEngine

LOGGER = logging.getLogger(__name__)


class EnsureUserCustomerService:
    """Give a user the customer they buy as, if they don't have one yet.

    A hosted subscription belongs to a user, so the customer made for them is
    the one that has a `user_ref_id`: that is how a payment is later turned into
    a license for them. It is made once, in Stripe first and then in the mirror.
    When the mirror write fails after Stripe made the customer, the customer is
    left in Stripe with no user, which is harmless: the next try makes another.
    """

    def __init__(
        self, domain_storage_engine: DomainStorageEngine, stripe_client: StripeClient
    ) -> None:
        """Constructor."""
        self._domain_storage_engine = domain_storage_engine
        self._stripe_client = stripe_client

    async def do_it(
        self, ctx: DomainContext, user: User, test_clock_id: str | None = None
    ) -> Customer:
        """The customer of the user, made if there was none.

        A test clock is for the customer that is made: one that exists is as it
        was made.
        """
        async with self._domain_storage_engine.get_unit_of_work() as uow:
            customer = await uow.get(CustomerRepository).find_by_user_ref_id(
                user.ref_id
            )
        if customer is not None:
            return customer

        stripe_customer_id = await self._stripe_client.create_customer(
            user.email_address, str(user.name), user.ref_id, test_clock_id
        )
        try:
            async with self._domain_storage_engine.get_unit_of_work() as uow:
                return await uow.get_for(Customer).create(
                    Customer.new_customer(
                        ctx,
                        commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
                        stripe_customer_id=stripe_customer_id,
                        user_ref_id=user.ref_id,
                        email=user.email_address,
                        stripe_name=str(user.name),
                    )
                )
        except CustomerAlreadyExistsError:
            # Two requests raced, and the other one's customer is the one kept.
            LOGGER.info("User %s already became a customer", user.ref_id)
            async with self._domain_storage_engine.get_unit_of_work() as uow:
                existing = await uow.get(CustomerRepository).find_by_user_ref_id(
                    user.ref_id
                )
            if existing is None:
                raise
            return existing
