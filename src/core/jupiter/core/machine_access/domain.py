"""What a user has to do with letting machines act for them."""

import abc

from jupiter.core.machine_access.sub.api_key.root import APIKey
from jupiter.core.machine_access.sub.mcp_key.root import MCPKey
from jupiter.core.machine_access.sub.oauth_grant.root import OAuthGrant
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
class MachineAccessDomain(TrunkEntity):
    """The ways a user lets a machine, rather than a person, act for them.

    Every user has one, like the score log. What they set up sits under it:
    API keys for scripts talking to the API, MCP keys for the MCP service, and
    the OAuth grants of the apps connected to it.
    It is not the access control domain, which is the one root all sharing
    hangs off.
    """

    user: ParentLink

    api_keys = ContainsMany(APIKey, machine_access_domain_ref_id=IsRefId())
    mcp_keys = ContainsMany(MCPKey, machine_access_domain_ref_id=IsRefId())
    oauth_grants = ContainsMany(OAuthGrant, machine_access_domain_ref_id=IsRefId())

    @staticmethod
    @create_entity_action
    def new_machine_access_domain(
        ctx: DomainContext,
        user_ref_id: EntityId,
    ) -> "MachineAccessDomain":
        """Create the machine access domain of a user."""
        return MachineAccessDomain._create(
            ctx,
            user=ParentLink(user_ref_id),
        )


class MachineAccessDomainRepository(
    TrunkEntityRepository[MachineAccessDomain], abc.ABC
):
    """A repository of machine access domains."""
