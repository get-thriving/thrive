"""Tests for changing a habit stack."""

from typing import Any

import pytest
from jupiter.core.apps.habits.sub.habit.use_case.archive import (
    HabitArchiveArgs,
    HabitArchiveUseCase,
)
from jupiter.core.apps.habits.sub.stack.name import HabitStackName
from jupiter.core.apps.habits.sub.stack.root import HabitStack
from jupiter.core.apps.habits.sub.stack.use_case.update import (
    HabitStackUpdateArgs,
    HabitStackUpdateResult,
    HabitStackUpdateUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    habit_link,
    habit_stack_link,
    load_habit,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
    the_root_aspect,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError

_FIELDS = ("name", "habit_ref_ids", "aspect_ref_id", "chapter_ref_id", "goal_ref_id")


async def _update(
    world: World,
    stack: HabitStack,
    *,
    as_user: EntityId | None = None,
    **changes: Any,
) -> HabitStackUpdateResult:
    actions: dict[str, UpdateAction[Any]] = {
        field: (
            UpdateAction.change_to(changes[field])
            if field in changes
            else UpdateAction.do_nothing()
        )
        for field in _FIELDS
    }
    return await world.execute(
        HabitStackUpdateUseCase,
        HabitStackUpdateArgs(ref_id=stack.ref_id, **actions),
        as_user=as_user,
    )


async def test_the_owner_renames_their_stack(world: World) -> None:
    """And its habits are left as they are."""
    habit = await a_habit(world)
    stack = await a_habit_stack(world, "Morning routine", habit)

    result = await _update(world, stack, name=HabitStackName("Sunday cleaning"))

    assert result.updated_habit_stack.name == HabitStackName("Sunday cleaning")
    assert result.updated_habits == []
    assert (await load_habit(world, habit)).stack_ref_id == stack.ref_id


async def test_its_habits_change_to_those_given(world: World) -> None:
    """Those that joined or left are told back."""
    leaving = await a_habit(world, "Dust the shelves")
    joining = await a_habit(world, "Read a book")
    stack = await a_habit_stack(world, "Morning routine", leaving)

    result = await _update(world, stack, habit_ref_ids=[joining.ref_id])

    assert {it.ref_id for it in result.updated_habits} == {
        leaving.ref_id,
        joining.ref_id,
    }
    assert (await load_habit(world, leaving)).stack_ref_id is None
    assert (await load_habit(world, joining)).stack_ref_id == stack.ref_id
    emptied = await _update(world, stack, habit_ref_ids=[])
    assert [it.ref_id for it in emptied.updated_habits] == [joining.ref_id]


async def test_its_habits_must_be_fit_to_join(world: World) -> None:
    """Named once, of its period, and in its workspace."""
    habit = await a_habit(world)
    monthly = await a_habit(world, "Clean the oven", period=RecurringTaskPeriod.MONTHLY)
    stack = await a_habit_stack(world)
    bob = await another_user(world)
    bobs_habit = await a_habit(world, "Bob's habit", as_user=bob)
    await invite(
        world,
        habit_link(bobs_habit),
        world.user_ref_id,
        level=AccessLevel.WRITER,
        as_user=bob,
    )

    with pytest.raises(InputValidationError, match="unique"):
        await _update(world, stack, habit_ref_ids=[habit.ref_id, habit.ref_id])
    with pytest.raises(InputValidationError, match="period"):
        await _update(world, stack, habit_ref_ids=[monthly.ref_id])
    with pytest.raises(InputValidationError, match="not in the workspace"):
        await _update(world, stack, habit_ref_ids=[bobs_habit.ref_id])
    assert (await load_habit(world, bobs_habit)).stack_ref_id is None


async def test_it_moves_in_the_life_plan(world: World) -> None:
    """With a chapter and goal of its new aspect, not one of another."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    stack = await a_habit_stack(world)

    result = await _update(
        world,
        stack,
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )

    moved = result.updated_habit_stack
    assert (moved.aspect_ref_id, moved.chapter_ref_id, moved.goal_ref_id) == (
        aspect.ref_id,
        chapter.ref_id,
        goal.ref_id,
    )
    root = await the_root_aspect(world)
    with pytest.raises(InputValidationError, match="Chapter does not belong"):
        await _update(world, moved, aspect_ref_id=root.ref_id)
    with pytest.raises(InputValidationError, match="Goal does not belong"):
        await _update(world, moved, aspect_ref_id=root.ref_id, chapter_ref_id=None)


@pytest.mark.parametrize("what", ["aspect_ref_id", "chapter_ref_id", "goal_ref_id"])
async def test_without_a_life_plan_it_cannot_be_moved_in_one(
    world: World, what: str
) -> None:
    """A workspace that has it off cannot name an aspect, chapter or goal."""
    stack = await a_habit_stack(world)
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _update(world, stack, **{what: EntityId("1")})


async def test_a_writer_can_change_it_but_not_move_it_out(world: World) -> None:
    """Not into an aspect of their own; a reader cannot change it at all."""
    bob, bobs_workspace_ref_id = await world.sign_up(
        EmailAddress("bob@example.com"), name="Bob"
    )
    carol = await another_user(world, "Carol", "carol@example.com")
    stack = await a_habit_stack(world)
    await invite(world, habit_stack_link(stack), bob, level=AccessLevel.WRITER)
    await invite(world, habit_stack_link(stack), carol, level=AccessLevel.READER)
    bobs_aspect = await an_aspect(
        world,
        "Bob's",
        parent=await the_root_aspect(world, bobs_workspace_ref_id),
        as_user=bob,
    )

    result = await _update(
        world, stack, name=HabitStackName("Sunday cleaning"), as_user=bob
    )

    assert result.updated_habit_stack.name == HabitStackName("Sunday cleaning")
    with pytest.raises(InputValidationError, match="not in the workspace"):
        await _update(world, stack, aspect_ref_id=bobs_aspect.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, stack, name=HabitStackName("Mine"), as_user=carol)


async def test_an_archived_habit_cannot_join(world: World) -> None:
    """It is not found."""
    habit = await a_habit(world, "Stretch")
    stack = await a_habit_stack(world)
    await world.execute(HabitArchiveUseCase, HabitArchiveArgs(ref_id=habit.ref_id))

    with pytest.raises(InputValidationError, match="could not be found"):
        await _update(world, stack, habit_ref_ids=[habit.ref_id])


async def test_without_a_life_plan_it_is_still_renamed(world: World) -> None:
    """And left where it is in it."""
    stack = await a_habit_stack(world)
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    result = await _update(world, stack, name=HabitStackName("Evening routine"))

    assert result.updated_habit_stack.name == HabitStackName("Evening routine")


async def test_it_changes_chapter_or_goal_in_its_aspect(world: World) -> None:
    """The aspect it stays in is the one they must be of."""
    aspect = await an_aspect(world)
    first = await a_chapter(world, aspect)
    second = await a_chapter(world, aspect, "Later")
    goal = await a_goal(world, aspect)
    stack = (
        await _update(
            world,
            await a_habit_stack(world),
            aspect_ref_id=aspect.ref_id,
            chapter_ref_id=first.ref_id,
        )
    ).updated_habit_stack

    with_chapter = (
        await _update(world, stack, chapter_ref_id=second.ref_id)
    ).updated_habit_stack
    with_goal = (
        await _update(world, with_chapter, goal_ref_id=goal.ref_id)
    ).updated_habit_stack

    assert (
        with_goal.aspect_ref_id,
        with_goal.chapter_ref_id,
        with_goal.goal_ref_id,
    ) == (
        aspect.ref_id,
        second.ref_id,
        goal.ref_id,
    )
