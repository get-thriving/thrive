"""A service that computes how many levels hang under an aspect."""

from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import DomainUnitOfWork


class AspectComputeSubtreeHeightService:
    """A service that computes how many levels hang under an aspect.

    An aspect with no children has height 0, one with only children 1, etc.
    Moving an aspect moves all of them with it.
    """

    async def do_it(self, uow: DomainUnitOfWork, aspect: Aspect) -> int:
        """Compute the height of the subtree of live aspects under an aspect."""
        all_aspects = await uow.get_for(Aspect).find_all(
            parent_ref_id=aspect.life_plan.ref_id, allow_archived=False
        )
        children: dict[EntityId, list[EntityId]] = {}
        for other in all_aspects:
            if other.parent_aspect_ref_id is not None:
                children.setdefault(other.parent_aspect_ref_id, []).append(other.ref_id)

        height = 0
        level = children.get(aspect.ref_id, [])
        seen = {aspect.ref_id}
        while level:
            height += 1
            seen.update(level)
            level = [
                child
                for ref_id in level
                for child in children.get(ref_id, [])
                if child not in seen
            ]
        return height
