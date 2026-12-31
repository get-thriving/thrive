"""Tests for creating a habit stack."""

from typing import Any

import pytest
from jupiter.core.apps.habits.sub.habit.use_case.archive import (
    HabitArchiveArgs,
    HabitArchiveUseCase,
)
from jupiter.core.apps.habits.sub.stack.name import HabitStackName
from jupiter.core.apps.habits.sub.stack.use_case.create import HabitStackCreateUseCase
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    habit_link,
    habit_stack_create_args,
    load_habit,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
    the_root_aspect,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_stack_is_made_of_the_habits_given(world: World) -> None:
    """Under the root aspect, unless told otherwise."""
    first = await a_habit(world, "Dust the shelves")
    second = await a_habit(world, "Read a book")

    stack = await a_habit_stack(world, "Morning routine", first, second)

    assert stack.name == HabitStackName("Morning routine")
    assert stack.period == RecurringTaskPeriod.WEEKLY
    assert stack.aspect_ref_id == (await the_root_aspect(world)).ref_id
    assert (await load_habit(world, first)).stack_ref_id == stack.ref_id
    assert (await load_habit(world, second)).stack_ref_id == stack.ref_id


async def test_its_habits_must_be_of_its_period(world: World) -> None:
    """A weekly habit does not go in a monthly stack."""
    habit = await a_habit(world)

    with pytest.raises(InputValidationError, match="period"):
        await a_habit_stack(world, "Monthly", habit, period=RecurringTaskPeriod.MONTHLY)


async def test_its_habits_are_named_once_and_all_found(world: World) -> None:
    """No habit twice, none missing, and none archived."""
    habit = await a_habit(world)
    archived = await a_habit(world, "Gone")
    await world.execute(HabitArchiveUseCase, HabitArchiveArgs(ref_id=archived.ref_id))

    with pytest.raises(InputValidationError, match="unique"):
        await world.execute(
            HabitStackCreateUseCase,
            habit_stack_create_args(habit_ref_ids=[habit.ref_id, habit.ref_id]),
        )
    with pytest.raises(EntityNotFoundError):
        await world.execute(
            HabitStackCreateUseCase,
            habit_stack_create_args(habit_ref_ids=[EntityId("999")]),
        )
    with pytest.raises(InputValidationError, match="could not be found"):
        await world.execute(
            HabitStackCreateUseCase,
            habit_stack_create_args(habit_ref_ids=[habit.ref_id, archived.ref_id]),
        )


async def test_a_habit_shared_from_another_workspace_is_refused(
    world: World,
) -> None:
    """A stack and its habits are in the same workspace."""
    bob = await another_user(world)
    bobs_habit = await a_habit(world, "Bob's habit", as_user=bob)
    await invite(
        world,
        habit_link(bobs_habit),
        world.user_ref_id,
        level=AccessLevel.WRITER,
        as_user=bob,
    )

    with pytest.raises(InputValidationError, match="not in the workspace"):
        await a_habit_stack(world, "Morning routine", bobs_habit)
    assert (await load_habit(world, bobs_habit)).stack_ref_id is None


async def test_a_chapter_or_goal_must_be_of_the_aspect(world: World) -> None:
    """The one given, or the root one."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)

    stack = await a_habit_stack(
        world,
        "Morning routine",
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )

    assert (stack.aspect_ref_id, stack.chapter_ref_id, stack.goal_ref_id) == (
        aspect.ref_id,
        chapter.ref_id,
        goal.ref_id,
    )
    with pytest.raises(InputValidationError, match="Chapter does not belong"):
        await a_habit_stack(world, "Other", chapter_ref_id=chapter.ref_id)
    with pytest.raises(InputValidationError, match="Goal does not belong"):
        await a_habit_stack(world, "Other", goal_ref_id=goal.ref_id)


@pytest.mark.parametrize("what", ["aspect_ref_id", "chapter_ref_id", "goal_ref_id"])
async def test_without_a_life_plan_no_place_in_it_is_taken(
    world: World, what: str
) -> None:
    """A workspace that has it off cannot name an aspect, chapter or goal."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)
    place: dict[str, Any] = {what: EntityId("1")}

    with pytest.raises(UnavailableForContextError):
        await world.execute(HabitStackCreateUseCase, habit_stack_create_args(**place))


async def test_without_a_life_plan_a_stack_is_still_made(world: World) -> None:
    """Outside of it."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    result = await world.execute(
        HabitStackCreateUseCase, habit_stack_create_args("Evening routine")
    )

    assert str(result.new_habit_stack.name) == "Evening routine"
