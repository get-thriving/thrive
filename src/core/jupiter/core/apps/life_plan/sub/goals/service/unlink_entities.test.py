"""Tests for unlinking what is linked to a goal."""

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
from jupiter.core.apps.life_plan.sub.goals.service.unlink_entities import (
    GoalUnlinkEntitiesService,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_goal,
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


async def _goal_of(
    world: World, kind: type[CrownEntity], ref_id: EntityId
) -> EntityId | None:
    async with world.uow() as uow:
        entity = await uow.get_for(kind).load_by_id(ref_id, allow_archived=True)
    goal_ref_id = vars(entity)["goal_ref_id"]
    assert goal_ref_id is None or isinstance(goal_ref_id, EntityId)
    return goal_ref_id


async def test_everything_linked_to_the_goal_loses_it(world: World) -> None:
    """Of every kind, keeping the aspect; other goals stay linked."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    sleep = await a_goal(world, health, "Sleep eight hours")
    on_marathon = {"aspect_ref_id": health.ref_id, "goal_ref_id": marathon.ref_id}
    big_plan = await a_big_plan(world, "Get fit", **on_marathon)
    initiative = await an_initiative(world, "Be in shape", **on_marathon)
    chore = await a_chore(world, "Clean the running shoes", **on_marathon)
    chore_stack = await a_chore_stack(world, "Gear chores", **on_marathon)
    habit = await a_habit(world, "Run", **on_marathon)
    habit_stack = await a_habit_stack(world, "Morning routine", **on_marathon)
    todo = (await a_todo(world, "Buy shoes", **on_marathon)).new_todo_task
    other = await a_big_plan(
        world, "Dark room", aspect_ref_id=health.ref_id, goal_ref_id=sleep.ref_id
    )
    plan = (
        await world.execute(
            TimePlanCreateUseCase,
            TimePlanCreateArgs(
                right_now=ADate.from_str("2026-06-15"),
                period=RecurringTaskPeriod.WEEKLY,
                goal_ref_ids=[marathon.ref_id, sleep.ref_id],
            ),
        )
    ).new_time_plan

    async with world.uow() as uow:
        await GoalUnlinkEntitiesService().unlink_entities(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            await the_life_plan(world),
            marathon,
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
        assert await _goal_of(world, kind, ref_id) is None, kind
    async with world.uow() as uow:
        stored_big_plan = await uow.get_for(BigPlan).load_by_id(big_plan.ref_id)
    assert stored_big_plan.aspect_ref_id == health.ref_id
    assert await _goal_of(world, BigPlan, other.ref_id) == sleep.ref_id
    assert (await life_plan_links_of(world, plan))[2] == [sleep.ref_id]
