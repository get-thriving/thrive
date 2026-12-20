"""Tests for the habits of a workspace."""

from jupiter.core.apps.habits.collection import HabitCollection
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.stack.root import HabitStack
from jupiter.core.apps.habits.testing.builders import a_habit, a_habit_stack
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def test_a_new_collection_belongs_to_its_workspace() -> None:
    """It holds the habits of one workspace."""
    collection = HabitCollection.new_habit_collection(
        make_domain_context(), EntityId("3")
    )

    assert collection.workspace.ref_id == EntityId("3")


async def test_each_workspace_has_one_holding_its_habits_and_stacks(
    world: World,
) -> None:
    """It is made with the workspace, and habits and their stacks go in it."""
    habit = await a_habit(world)
    stack = await a_habit_stack(world)

    async with world.uow() as uow:
        collection = await uow.get_for(HabitCollection).load_by_parent(
            world.workspace_ref_id
        )
        habits = await uow.get_for(Habit).find_all(collection.ref_id)
        stacks = await uow.get_for(HabitStack).find_all(collection.ref_id)

    assert [found.ref_id for found in habits] == [habit.ref_id]
    assert [found.ref_id for found in stacks] == [stack.ref_id]
