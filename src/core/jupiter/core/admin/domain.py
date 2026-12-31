"""What a user has to do with administering the instance."""

import abc

from jupiter.core.admin.invite import Invite
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    ContainsMany,
    IsRefId,
    ParentLink,
    TrunkEntity,
    create_entity_action,
    entity,
)
from jupiter.framework.storage.repository import TrunkEntityRepository


@entity("User")
class AdminDomain(TrunkEntity):
    """The administration of the instance, as far as one user goes.

    Every user has one, like the score log, whether they are an admin or not:
    what a user can do with it is a matter of their role, not of it existing.
    The invites an admin sends sit under their own.
    """

    user: ParentLink

    invites = ContainsMany(Invite, admin_domain_ref_id=IsRefId())

    @staticmethod
    @create_entity_action
    def new_admin_domain(
        ctx: DomainContext,
        user_ref_id: EntityId,
    ) -> "AdminDomain":
        """Create the admin domain of a user."""
        return AdminDomain._create(
            ctx,
            user=ParentLink(user_ref_id),
        )


class AdminDomainRepository(TrunkEntityRepository[AdminDomain], abc.ABC):
    """A repository of admin domains."""
