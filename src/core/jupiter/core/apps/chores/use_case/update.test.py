"""Tests for changing a chore."""

from typing import Any

import pytest
from jupiter.core.apps.chores.name import ChoreName
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    chore_link,
    chore_stack_link,
)
from jupiter.core.apps.chores.use_case.update import (
    ChoreUpdateArgs,
    ChoreUpdateResult,
    ChoreUpdateUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
    the_root_aspect,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import Schedulability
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

_FIELDS = (
    "name",
    "aspect_ref_id",
    "chapter_ref_id",
    "goal_ref_id",
    "stack_ref_id",
    "is_key",
    "eisen",
    "difficulty",
    "actionable_from_day",
    "actionable_from_month",
    "due_at_day",
    "due_at_month",
    "must_do",
    "skip_rule",
    "start_at_date",
    "end_at_date",
    "schedulability",
    "scheduling_event_duration_mins",
    "scheduling_event_count",
    "suspended",
)


async def _update(
    world: World, chore: Chore, *, as_user: EntityId | None = None, **changes: Any
) -> ChoreUpdateResult:
    actions: dict[str, UpdateAction[Any]] = {
        field: (
            UpdateAction.change_to(changes[field])
            if field in changes
            else UpdateAction.do_nothing()
        )
        for field in _FIELDS
    }
    return await world.execute(
        ChoreUpdateUseCase,
        ChoreUpdateArgs(ref_id=chore.ref_id, **actions),
        as_user=as_user,
    )


async def test_the_owner_changes_their_chore(world: World) -> None:
    """Only what they ask to change."""
    chore = await a_chore(world)

    result = await _update(
        world,
        chore,
        name=ChoreName("Feed the cat"),
        is_key=True,
        must_do=True,
        suspended=True,
    )

    updated = result.updated_chore
    assert updated.name == ChoreName("Feed the cat")
    assert (updated.is_key, updated.must_do, updated.suspended) == (True, True, True)
    assert updated.gen_params == chore.gen_params
    assert updated.scheduling_params == chore.scheduling_params


async def test_how_its_tasks_are_made_changes_together(world: World) -> None:
    """The period stays; the rest of what is asked changes."""
    chore = await a_chore(world)

    result = await _update(
        world, chore, eisen=Eisen.IMPORTANT, difficulty=Difficulty.HARD
    )

    gen_params = result.updated_chore.gen_params
    assert gen_params.period == RecurringTaskPeriod.WEEKLY
    assert (gen_params.eisen, gen_params.difficulty) == (
        Eisen.IMPORTANT,
        Difficulty.HARD,
    )


async def test_its_scheduling_can_change(world: World) -> None:
    """To being scheduled as events."""
    chore = await a_chore(world)

    result = await _update(
        world,
        chore,
        schedulability=Schedulability.SCHEDULABLE,
        scheduling_event_duration_mins=30,
        scheduling_event_count=2,
    )

    assert result.updated_chore.scheduling_params != chore.scheduling_params


async def test_it_moves_to_an_aspect_its_chapter_and_goal_must_be_of(
    world: World,
) -> None:
    """A chapter or goal of another aspect is refused."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    other_chapter = await a_chapter(world, await an_aspect(world, "Wealth"), "Job")
    chore = await a_chore(world)

    result = await _update(
        world,
        chore,
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )

    assert (
        result.updated_chore.aspect_ref_id,
        result.updated_chore.chapter_ref_id,
        result.updated_chore.goal_ref_id,
    ) == (aspect.ref_id, chapter.ref_id, goal.ref_id)
    with pytest.raises(InputValidationError, match="Chapter does not belong"):
        await _update(world, chore, chapter_ref_id=other_chapter.ref_id)
    with pytest.raises(InputValidationError, match="Goal does not belong"):
        await _update(
            world,
            chore,
            goal_ref_id=(await a_goal(world, await an_aspect(world, "Fun"))).ref_id,
        )


async def test_what_it_keeps_must_be_of_the_aspect_it_moves_to(world: World) -> None:
    """Its chapter and goal are not left behind in the old one."""
    aspect = await an_aspect(world)
    chore = await a_chore(world, aspect_ref_id=aspect.ref_id)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    root = await the_root_aspect(world)
    await _update(world, chore, chapter_ref_id=chapter.ref_id, goal_ref_id=goal.ref_id)

    with pytest.raises(InputValidationError, match="Chapter does not belong"):
        await _update(world, chore, aspect_ref_id=root.ref_id)
    with pytest.raises(InputValidationError, match="Goal does not belong"):
        await _update(world, chore, aspect_ref_id=root.ref_id, chapter_ref_id=None)
    moved = await _update(
        world, chore, aspect_ref_id=root.ref_id, chapter_ref_id=None, goal_ref_id=None
    )
    assert moved.updated_chore.aspect_ref_id == root.ref_id


async def test_without_a_life_plan_it_cannot_be_moved_in_one(world: World) -> None:
    """But it can still change otherwise."""
    chore = await a_chore(world)
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    for field in ("aspect_ref_id", "chapter_ref_id", "goal_ref_id"):
        with pytest.raises(UnavailableForContextError):
            await _update(world, chore, **{field: EntityId("1")})
    result = await _update(world, chore, name=ChoreName("Feed the cat"))
    assert result.updated_chore.name == ChoreName("Feed the cat")


async def test_it_joins_and_leaves_a_stack_of_its_period(world: World) -> None:
    """A stack of another period is refused."""
    chore = await a_chore(world)
    weekly = await a_chore_stack(world)
    monthly = await a_chore_stack(
        world, "Monthly cleaning", period=RecurringTaskPeriod.MONTHLY
    )

    joined = await _update(world, chore, stack_ref_id=weekly.ref_id)
    left = await _update(world, chore, stack_ref_id=None)

    assert joined.updated_chore.stack_ref_id == weekly.ref_id
    assert left.updated_chore.stack_ref_id is None
    with pytest.raises(InputValidationError, match="period"):
        await _update(world, chore, stack_ref_id=monthly.ref_id)


async def test_a_writer_can_change_it_but_not_move_it_out(world: World) -> None:
    """Not into an aspect or stack of their own; a reader cannot change it at all."""
    bob, bobs_workspace_ref_id = await world.sign_up(
        EmailAddress("bob@example.com"), name="Bob"
    )
    carol = await another_user(world, "Carol", "carol@example.com")
    chore = await a_chore(world)
    await invite(world, chore_link(chore), bob, level=AccessLevel.WRITER)
    await invite(world, chore_link(chore), carol, level=AccessLevel.READER)
    bobs_aspect = await an_aspect(
        world,
        "Bob's",
        parent=await the_root_aspect(world, bobs_workspace_ref_id),
        as_user=bob,
    )
    bobs_stack = await a_chore_stack(world, "Bob's cleaning", as_user=bob)

    result = await _update(world, chore, name=ChoreName("Feed the cat"), as_user=bob)

    assert result.updated_chore.name == ChoreName("Feed the cat")
    with pytest.raises(InputValidationError, match="not in the workspace"):
        await _update(world, chore, aspect_ref_id=bobs_aspect.ref_id, as_user=bob)
    with pytest.raises(InputValidationError, match="not in the workspace"):
        await _update(world, chore, stack_ref_id=bobs_stack.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, chore, name=ChoreName("Mine"), as_user=carol)


async def test_a_shared_stack_is_not_a_way_out_either(world: World) -> None:
    """A stack shared with the owner, but someone else's, is refused."""
    bob = await another_user(world)
    bobs_stack = await a_chore_stack(world, "Bob's cleaning", as_user=bob)
    await invite(
        world,
        chore_stack_link(bobs_stack),
        world.user_ref_id,
        level=AccessLevel.WRITER,
        as_user=bob,
    )
    chore = await a_chore(world)

    with pytest.raises(InputValidationError, match="not in the workspace"):
        await _update(world, chore, stack_ref_id=bobs_stack.ref_id)
