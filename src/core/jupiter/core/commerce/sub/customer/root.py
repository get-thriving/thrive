"""A customer of Thrive, as Stripe knows them."""

import abc

from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.common.email_address import EmailAddress
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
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
class Customer(LeafSupportEntity):
    """A customer of Thrive, as Stripe knows them.

    A hosted customer is a user, and has a `user_ref_id`. Someone who buys a
    self-hosted license has no account, and has none. The email is what Stripe
    holds, and what a license is sent to. The name of the entity is what
    Stripe has as the name, or the email when it has none.
    """

    commerce_domain: ParentLink
    stripe_customer_id: StripeCustomerId
    user_ref_id: EntityId | None
    email: EmailAddress | None

    @staticmethod
    @create_entity_action
    def new_customer(
        ctx: DomainContext,
        commerce_domain_ref_id: EntityId,
        stripe_customer_id: StripeCustomerId,
        user_ref_id: EntityId | None,
        email: EmailAddress | None,
        stripe_name: str | None,
    ) -> "Customer":
        """Create the mirror of a Stripe customer."""
        return Customer._create(
            ctx,
            name=Customer.name_for(stripe_customer_id, email, stripe_name),
            commerce_domain=ParentLink(commerce_domain_ref_id),
            stripe_customer_id=stripe_customer_id,
            user_ref_id=user_ref_id,
            email=email,
        )

    @update_entity_action
    def refresh(
        self,
        ctx: DomainContext,
        email: EmailAddress | None,
        stripe_name: str | None,
    ) -> "Customer":
        """Take what Stripe says of the customer."""
        return self._new_version(
            ctx,
            name=Customer.name_for(self.stripe_customer_id, email, stripe_name),
            email=email,
        )

    @staticmethod
    def name_for(
        stripe_customer_id: StripeCustomerId,
        email: EmailAddress | None,
        stripe_name: str | None,
    ) -> EntityName:
        """What to call a customer: their name, their email, or their Stripe id."""
        if stripe_name is not None and stripe_name.strip() != "":
            return EntityName(stripe_name.strip()[:100])
        if email is not None:
            return EntityName(str(email))
        return EntityName(str(stripe_customer_id))


class CustomerNotFoundError(EntityNotFoundError):
    """Error raised when a customer is not found."""


class CustomerAlreadyExistsError(EntityAlreadyExistsError):
    """Error raised when a customer already exists."""


class CustomerRepository(LeafEntityRepository[Customer], abc.ABC):
    """A repository for customers."""

    @abc.abstractmethod
    async def find_by_stripe_customer_id(
        self, stripe_customer_id: StripeCustomerId
    ) -> Customer | None:
        """The customer with this id in Stripe, if there is one."""

    @abc.abstractmethod
    async def find_by_user_ref_id(self, user_ref_id: EntityId) -> Customer | None:
        """The customer that is this user, if there is one."""

    @abc.abstractmethod
    async def find_all_by_email(self, email: EmailAddress) -> list[Customer]:
        """The customers Stripe has under this email, whatever its case, newest first.

        The same person can buy twice, for two instances, which makes two.
        """
