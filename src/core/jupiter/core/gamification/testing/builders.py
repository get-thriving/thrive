"""Builders for scores and streaks, in a `World`."""

from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.habits.streak_mark import (
    HabitStreakMark,
    HabitStreakMarkRepository,
)
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.streak_run import StreakRun
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan,
    a_todo_task,
    store_habit_task,
)
from jupiter.core.gamification.record_streak_result import RecordStreakResult
from jupiter.core.gamification.score_log import ScoreLog
from jupiter.core.gamification.score_log_entry import ScoreLogEntry
from jupiter.core.gamification.service.record_score import (
    RecordScoreResult,
    RecordScoreService,
)
from jupiter.core.gamification.service.record_streak import RecordStreakService
from jupiter.core.gamification.service.streak_overview import StreakOverviewService
from jupiter.core.gamification.streak_day import StreakDayRepository
from jupiter.core.gamification.user_streak_overview import UserStreakOverview
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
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


def june_run(days: int, start: int, end: int) -> StreakRun:
    """A run in the June the tests are in."""
    return StreakRun(
        days=days,
        start_date=ADate.from_components(2026, 6, start),
        end_date=ADate.from_components(2026, 6, end),
    )


async def record_streak(
    world: World, inbox_task: InboxTask
) -> RecordStreakResult | None:
    """Record a task in the streaks of the world's user."""
    user, workspace = await world.user(), await world.workspace()
    async with world.uow() as uow:
        return await RecordStreakService().record_task(
            world.domain_context(), uow, user, workspace, inbox_task
        )


async def do_a_task_on(world: World, *june_days: int) -> None:
    """Do a new task on each of some days, and leave the time on the last."""
    for day in june_days:
        world.time.set(Timestamp.from_components(2026, 6, day, 9, 0))
        await record_streak(world, await a_task(world))


async def do_a_habit_on(world: World, habit: Habit, *june_days: int) -> None:
    """Do a task of a habit on each of some days, and leave the time on the last."""
    for day in june_days:
        world.time.set(Timestamp.from_components(2026, 6, day, 9, 0))
        now = world.time.get_current_time()
        await record_streak(
            world,
            await store_habit_task(world, habit.ref_id, at=now, completed_at=now),
        )


async def mark_habit_on(world: World, habit: Habit, *june_days: int) -> None:
    """Have a habit with a task to do for each of some days."""
    async with world.uow() as uow:
        await uow.get(HabitStreakMarkRepository).upsert_all(
            [
                HabitStreakMark.new_mark(
                    world.domain_context(),
                    habit_ref_id=habit.ref_id,
                    date=ADate.from_components(2026, 6, day),
                    statuses={EntityId("999"): InboxTaskStatus.NOT_STARTED},
                )
                for day in june_days
            ]
        )


async def streak_days_of(world: World) -> dict[str, tuple[int, int]]:
    """How many tasks, and of them habits, were done on each day by the user."""
    log = await score_log_of(world)
    async with world.uow() as uow:
        days = await uow.get(StreakDayRepository).find_all(log.ref_id)
    return {
        str(day.date): (len(day.inbox_task_ref_ids), len(day.habit_inbox_task_ref_ids))
        for day in sorted(days, key=lambda day: day.date)
    }


async def streaks_of(world: World) -> UserStreakOverview:
    """Where the world's user stands with their streaks now."""
    user, workspace = await world.user(), await world.workspace()
    async with world.uow() as uow:
        return await StreakOverviewService().do_it(
            uow, user, workspace, world.time.get_current_time()
        )
