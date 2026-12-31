"""Implementation for aspects repo via PostgreSQL."""

from jupiter.core.apps.life_plan.sub.aspects.root import Aspect, AspectRepository
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.postgres.repository import PostgresLeafEntityRepository
from jupiter.framework.storage.repository import EntityNotFoundError


class PostgresAspectRepository(PostgresLeafEntityRepository[Aspect], AspectRepository):
    """Postgres implementation of the aspect repository."""

    async def load_root_aspect(self, parent_ref_id: EntityId) -> Aspect:
        """Load the root aspect."""
        aspects = await self.find_all_generic(
            parent_ref_id=parent_ref_id,
            allow_archived=False,
            parent_aspect_ref_id=None,
        )

        if len(aspects) == 0:
            raise EntityNotFoundError(
                f"The life plan {parent_ref_id} has no root aspect"
            )

        return aspects[0]
