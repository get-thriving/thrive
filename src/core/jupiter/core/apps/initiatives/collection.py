"""An initiative collection."""

from jupiter.core.apps.initiatives.root import Initiative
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


@entity("Workspace")
class InitiativeCollection(TrunkEntity):
    """An initiative collection."""

    workspace: ParentLink

    initiatives = ContainsMany(Initiative, initiative_collection_ref_id=IsRefId())

    @staticmethod
    @create_entity_action
    def new_initiative_collection(
        ctx: DomainContext,
        workspace_ref_id: EntityId,
    ) -> "InitiativeCollection":
        """Create an initiative collection."""
        return InitiativeCollection._create(ctx, workspace=ParentLink(workspace_ref_id))
