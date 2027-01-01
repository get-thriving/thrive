"""Tests for unlinking what is linked to a chapter."""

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
from jupiter.core.apps.life_plan.sub.chapters.service.unlink_entities import (
    ChapterUnlinkEntitiesService,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    an_aspect,
    the_life_plan,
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


async def _chapter_of(
    world: World, kind: type[CrownEntity], ref_id: EntityId
) -> EntityId | None:
    async with world.uow() as uow:
        entity = await uow.get_for(kind).load_by_id(ref_id, allow_archived=True)
    chapter_ref_id = vars(entity)["chapter_ref_id"]
    assert chapter_ref_id is None or isinstance(chapter_ref_id, EntityId)
    return chapter_ref_id


async def test_everything_linked_to_the_chapter_loses_it(world: World) -> None:
    """Of every kind; other chapters stay linked."""
    health = await an_aspect(world, "Health")
    training = await a_chapter(world, health, "Training")
    rest = await a_chapter(world, health, "Rest")
    on_training = {"aspect_ref_id": health.ref_id, "chapter_ref_id": training.ref_id}
    big_plan = await a_big_plan(world, "Get fit", **on_training)
    initiative = await an_initiative(world, "Be in shape", **on_training)
    chore = await a_chore(world, "Clean the gym bag", **on_training)
    chore_stack = await a_chore_stack(world, "Gym chores", **on_training)
    habit = await a_habit(world, "Stretch", **on_training)
    habit_stack = await a_habit_stack(world, "Morning routine", **on_training)
    todo = (await a_todo(world, "Buy shoes", **on_training)).new_todo_task
    other = await a_big_plan(
        world, "Sleep more", aspect_ref_id=health.ref_id, chapter_ref_id=rest.ref_id
    )
    plan = (
        await world.execute(
            TimePlanCreateUseCase,
            TimePlanCreateArgs(
                right_now=ADate.from_str("2026-06-15"),
                period=RecurringTaskPeriod.WEEKLY,
                chapter_ref_ids=[training.ref_id, rest.ref_id],
            ),
        )
    ).new_time_plan

    async with world.uow() as uow:
        await ChapterUnlinkEntitiesService().unlink_entities(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            await the_life_plan(world),
            training,
        )

    for kind, ref_id in (
        (BigPlan, big_plan.ref_id),
        (Initiative, initiative.ref_id),
        (Chore, chore.ref_id),
        (ChoreStack, chore_stack.ref_id),
        (Habit, habit.ref_id),
        (HabitStack, habit_stack.ref_id),
        (TodoTask, todo.ref_id),
    ):
        assert await _chapter_of(world, kind, ref_id) is None, kind
    assert await _chapter_of(world, BigPlan, other.ref_id) == rest.ref_id
    assert (await life_plan_links_of(world, plan))[0] == [rest.ref_id]
