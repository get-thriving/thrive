"""Builders for scores, in a `World`."""

from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan,
    a_todo_task,
)
from jupiter.core.gamification.score_log import ScoreLog
from jupiter.core.gamification.score_log_entry import ScoreLogEntry
from jupiter.core.gamification.service.record_score import (
    RecordScoreResult,
    RecordScoreService,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


async def a_task(
    world: World,
    status: InboxTaskStatus = InboxTaskStatus.DONE,
    *,
    difficulty: Difficulty = Difficulty.EASY,
    is_key: bool = False,
) -> InboxTask:
    """The inbox task of a new todo, put in a status, saved."""
    task = await a_todo_task(world)
    async with world.uow() as uow:
        stored = await uow.get_for(InboxTask).load_by_id(task.ref_id)
        return await uow.get_for(InboxTask).save(
            stored.update(
                world.domain_context(),
                name=UpdateAction.do_nothing(),
                status=UpdateAction.change_to(status),
                is_key=UpdateAction.change_to(is_key),
                actionable_date=UpdateAction.do_nothing(),
                due_date=UpdateAction.do_nothing(),
                eisen=UpdateAction.do_nothing(),
                difficulty=UpdateAction.change_to(difficulty),
            )
        )


async def a_plan(
    world: World,
    status: BigPlanStatus = BigPlanStatus.DONE,
    *,
    difficulty: Difficulty = Difficulty.EASY,
    is_key: bool = False,
) -> BigPlan:
    """A new big plan, put in a status, saved."""
    big_plan = await a_big_plan(world)
    async with world.uow() as uow:
        stored = await uow.get_for(BigPlan).load_by_id(big_plan.ref_id)
        return await uow.get_for(BigPlan).save(
            stored.update(
                world.domain_context(),
                name=UpdateAction.do_nothing(),
                status=UpdateAction.change_to(status),
                aspect_ref_id=UpdateAction.do_nothing(),
                chapter_ref_id=UpdateAction.do_nothing(),
                goal_ref_id=UpdateAction.do_nothing(),
                is_key=UpdateAction.change_to(is_key),
                eisen=UpdateAction.do_nothing(),
                difficulty=UpdateAction.change_to(difficulty),
                actionable_date=UpdateAction.do_nothing(),
                due_date=UpdateAction.do_nothing(),
                scheduling_params=UpdateAction.do_nothing(),
                dependency_ref_ids=UpdateAction.do_nothing(),
            )
        )


async def score_log_of(world: World, user_ref_id: EntityId | None = None) -> ScoreLog:
    """The score log of a user, the world's by default."""
    async with world.uow() as uow:
        return await uow.get_for(ScoreLog).load_by_parent(
            user_ref_id or world.user_ref_id
        )


async def record(world: World, task: InboxTask | BigPlan) -> RecordScoreResult | None:
    """Record the score of a task for the world's user, at the world's time."""
    user = await world.user()
    async with world.uow() as uow:
        return await RecordScoreService().record_task(
            world.domain_context(), uow, user, task
        )


async def entries_of(world: World) -> list[ScoreLogEntry]:
    """The score log entries of the world's user."""
    score_log = await score_log_of(world)
    async with world.uow() as uow:
        return await uow.get_for(ScoreLogEntry).find_all(score_log.ref_id)
