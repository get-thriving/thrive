"""Tests for moving what an aspect is linked to onto another aspect."""

from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.sub.stack.root import ChoreStack
from jupiter.core.apps.chores.testing.builders import a_chore, a_chore_stack
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.stack.root import HabitStack
from jupiter.core.apps.habits.testing.builders import a_habit, a_habit_stack
from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.testing.builders import an_initiative
from jupiter.core.apps.life_plan.partial_date import PartialDate
from jupiter.core.apps.life_plan.sub.aspects.service.reassign_linked_entities import (
    AspectReassignLinkedEntitiesService,
)
from jupiter.core.apps.life_plan.sub.chapters.name import ChapterName
from jupiter.core.apps.life_plan.sub.chapters.root import Chapter
from jupiter.core.apps.life_plan.sub.chapters.use_case.create import (
    ChapterCreateArgs,
    ChapterCreateUseCase,
)
from jupiter.core.apps.life_plan.sub.goals.root import Goal
from jupiter.core.apps.life_plan.sub.milestones.root import Milestone
from jupiter.core.apps.life_plan.sub.milestones.use_case.archive import (
    MilestoneArchiveArgs,
    MilestoneArchiveUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_goal,
    a_milestone,
    an_aspect,
)
from jupiter.core.apps.time_plans.testing.builders import life_plan_links_of
from jupiter.core.apps.time_plans.use_case.create import (
    TimePlanCreateArgs,
    TimePlanCreateUseCase,
)
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.entity import CrownEntity
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _aspect_of(
    world: World, kind: type[CrownEntity], ref_id: EntityId
) -> EntityId:
    async with world.uow() as uow:
        entity = await uow.get_for(kind).load_by_id(ref_id, allow_archived=True)
    aspect_ref_id = vars(entity)["aspect_ref_id"]
    assert isinstance(aspect_ref_id, EntityId)
    return aspect_ref_id


async def test_everything_on_the_old_aspect_moves_to_the_new_one(
    world: World,
) -> None:
    """Of every kind, archived things too; time plans drop the old aspect."""
    health = await an_aspect(world, "Health")
    fitness = await an_aspect(world, "Fitness")
    work = await an_aspect(world, "Work")
    on_health = {"aspect_ref_id": health.ref_id}
    big_plan = await a_big_plan(world, "Get fit", **on_health)
    initiative = await an_initiative(world, "Be in shape", **on_health)
    chore = await a_chore(world, "Clean the gym bag", **on_health)
    chore_stack = await a_chore_stack(world, "Gym chores", **on_health)
    habit = await a_habit(world, "Stretch", **on_health)
    habit_stack = await a_habit_stack(world, "Morning routine", **on_health)
    todo = (await a_todo(world, "Buy shoes", **on_health)).new_todo_task
    goal = await a_goal(world, health, "Run a marathon")
    milestone = await a_milestone(world, health, "First race", "2020-05-01")
    old_milestone = await a_milestone(world, health, "Old race", "2015-05-01")
    await world.execute(
        MilestoneArchiveUseCase, MilestoneArchiveArgs(ref_id=old_milestone.ref_id)
    )
    promotion = await a_milestone(world, work, "Promotion", "2021-01-01")
    chapter = (
        await world.execute(
            ChapterCreateUseCase,
            ChapterCreateArgs(
                name=ChapterName("Training"),
                aspect_ref_id=health.ref_id,
                start_date=PartialDate.from_milestone(promotion.ref_id),
                end_date=PartialDate.from_end(),
            ),
        )
    ).new_chapter
    plan = (
        await world.execute(
            TimePlanCreateUseCase,
            TimePlanCreateArgs(
                right_now=ADate.from_str("2026-06-15"),
                period=RecurringTaskPeriod.WEEKLY,
                aspect_ref_ids=[health.ref_id, work.ref_id],
            ),
        )
    ).new_time_plan

    async with world.uow() as uow:
        await AspectReassignLinkedEntitiesService().reassign_linked_entities(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            await world.workspace(),
            health,
            fitness,
        )

    for kind, ref_id in (
        (BigPlan, big_plan.ref_id),
        (Initiative, initiative.ref_id),
        (Chore, chore.ref_id),
        (ChoreStack, chore_stack.ref_id),
        (Habit, habit.ref_id),
        (HabitStack, habit_stack.ref_id),
        (TodoTask, todo.ref_id),
        (Goal, goal.ref_id),
        (Milestone, milestone.ref_id),
        (Milestone, old_milestone.ref_id),
        (Chapter, chapter.ref_id),
    ):
        assert await _aspect_of(world, kind, ref_id) == fitness.ref_id, kind
    assert await _aspect_of(world, Milestone, promotion.ref_id) == work.ref_id
    assert (await life_plan_links_of(world, plan))[1] == [work.ref_id]
