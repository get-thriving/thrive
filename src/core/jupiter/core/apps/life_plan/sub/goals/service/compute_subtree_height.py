"""A service that computes how many levels hang under a goal."""

from jupiter.core.apps.life_plan.sub.goals.root import Goal
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import DomainUnitOfWork


class GoalComputeSubtreeHeightService:
    """A service that computes how many levels hang under a goal.

    A goal with no children has height 0, one with only children 1, etc.
    Moving a goal moves all of them with it.
    """

    async def do_it(self, uow: DomainUnitOfWork, goal: Goal) -> int:
        """Compute the height of the subtree of live goals under a goal."""
        all_goals = await uow.get_for(Goal).find_all(
            parent_ref_id=goal.life_plan.ref_id, allow_archived=False
        )
        children: dict[EntityId, list[EntityId]] = {}
        for other in all_goals:
            if other.parent_goal_ref_id is not None:
                children.setdefault(other.parent_goal_ref_id, []).append(other.ref_id)

        height = 0
        level = children.get(goal.ref_id, [])
        seen = {goal.ref_id}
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
