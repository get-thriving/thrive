"""What a user has to do with being licensed."""

import abc

from jupiter.core.licensing.license import License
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
class LicenseDomain(TrunkEntity):
    """The licenses of a deployment, as far as one user goes.

    Every user has one, like the score log, whether they hold a license or not.
    The licenses installed for a user sit under their own. On an instance, the
    one it holds sits under the license domain of the admin who uploaded it.
    """

    user: ParentLink

    licenses = ContainsMany(License, license_domain_ref_id=IsRefId())

    @staticmethod
    @create_entity_action
    def new_license_domain(
        ctx: DomainContext,
        user_ref_id: EntityId,
    ) -> "LicenseDomain":
        """Create the license domain of a user."""
        return LicenseDomain._create(
            ctx,
            user=ParentLink(user_ref_id),
        )


class LicenseDomainRepository(TrunkEntityRepository[LicenseDomain], abc.ABC):
    """A repository of license domains."""
