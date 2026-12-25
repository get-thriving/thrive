"""Work that has to happen whenever an entity is removed."""

import abc

from jupiter.framework.context import DomainContext
from jupiter.framework.entity import Entity
from jupiter.framework.storage.repository import DomainUnitOfWork


class RemovalHook(abc.ABC):
    """Work a storage engine does each time an entity is removed.

    The engine runs every hook right after the entity's row is deleted, in the
    same unit of work, so what a hook does commits or rolls back with the
    removal. ``build_from_module_root`` finds the concrete hooks defined in the
    modules it scans and builds each with no arguments, the way it finds the
    repositories.
    """

    @abc.abstractmethod
    async def entity_removed(
        self, ctx: DomainContext, uow: DomainUnitOfWork, entity: Entity
    ) -> None:
        """React to the removal of an entity, done under ``ctx``."""
