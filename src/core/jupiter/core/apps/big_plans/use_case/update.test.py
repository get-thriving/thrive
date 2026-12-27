"""Tests for changing a big plan."""

from typing import Any

import pytest
from jupiter.core.apps.big_plans.name import BigPlanName
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.big_plans.testing.builders import (
    a_big_plan,
    a_milestone,
    big_plan_link,
)
from jupiter.core.apps.big_plans.use_case.update import (
    BigPlanUpdateArgs,
    BigPlanUpdateResult,
    BigPlanUpdateUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
    the_root_aspect,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan_task
from jupiter.core.features import UserFeature, WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.core.users.use_case.change_feature_flags import (
    UserChangeFeatureFlagsArgs,
    UserChangeFeatureFlagsUseCase,
)
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError

_USER = JupiterArchivalReason.USER

_FIELDS = (
    "name",
    "status",
    "aspect_ref_id",
    "chapter_ref_id",
    "goal_ref_id",
    "is_key",
    "eisen",
    "difficulty",
    "actionable_date",
    "due_date",
    "schedulability",
    "scheduling_event_duration_mins",
    "scheduling_event_count",
    "dependency_ref_ids",
)


async def _update(
    world: World,
    big_plan: BigPlan,
    *,
    as_user: EntityId | None = None,
    **changes: Any,
) -> BigPlanUpdateResult:
    fields: dict[str, UpdateAction[Any]] = {
        field: UpdateAction.do_nothing() for field in _FIELDS
    }
    fields.update(
        {key: UpdateAction.change_to(value) for key, value in changes.items()}
    )
    return await world.execute(
        BigPlanUpdateUseCase,
        BigPlanUpdateArgs(ref_id=big_plan.ref_id, **fields),
        as_user=as_user,
    )


async def test_the_owner_changes_their_big_plan(world: World) -> None:
    """And it is stored, with nothing more to say."""
    big_plan = await a_big_plan(world)

    result = await _update(
        world,
        big_plan,
        name=BigPlanName("Move flat"),
        status=BigPlanStatus.IN_PROGRESS,
        due_date=ADate.from_str("2026-07-31"),
    )

    async with world.uow() as uow:
        stored = await uow.get_for(BigPlan).load_by_id(big_plan.ref_id)
    assert stored == result.updated_big_plan
    assert stored.name == BigPlanName("Move flat")
    assert stored.status == BigPlanStatus.IN_PROGRESS
    assert stored.working_time is not None
    assert stored.due_date == ADate.from_str("2026-07-31")
    assert result.record_score_result is None


async def test_finishing_a_big_plan_scores_it_once(world: World) -> None:
    """With gamification on; with it off, not at all."""
    big_plan = await a_big_plan(world)
    other = await a_big_plan(world, "Sell car")
    await world.execute(
        UserChangeFeatureFlagsUseCase,
        UserChangeFeatureFlagsArgs(feature_flags={UserFeature.GAMIFICATION}),
    )

    done = await _update(world, big_plan, status=BigPlanStatus.DONE)
    again = await _update(world, big_plan, name=BigPlanName("Moved house"))
    await world.execute(
        UserChangeFeatureFlagsUseCase, UserChangeFeatureFlagsArgs(feature_flags=set())
    )
    unscored = await _update(world, other, status=BigPlanStatus.DONE)

    assert done.record_score_result is not None
    assert again.record_score_result is None
    assert unscored.record_score_result is None


async def test_the_dates_must_keep_the_milestones_in(world: World) -> None:
    """Neither may move past one."""
    big_plan = await a_big_plan(world)
    await a_milestone(world, big_plan.ref_id, "2026-07-10")

    with pytest.raises(InputValidationError, match="before new actionable date"):
        await _update(world, big_plan, actionable_date=ADate.from_str("2026-07-11"))
    with pytest.raises(InputValidationError, match="after new due date"):
        await _update(world, big_plan, due_date=ADate.from_str("2026-07-09"))
    await _update(
        world,
        big_plan,
        actionable_date=ADate.from_str("2026-07-10"),
        due_date=ADate.from_str("2026-07-10"),
    )


async def test_moving_aspect_leaves_the_tasks_be(world: World) -> None:
    """A task has no aspect: it is found through its big plan (ADR 0029)."""
    big_plan = await a_big_plan(world)
    task = await a_big_plan_task(world, big_plan)
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)

    result = await _update(
        world,
        big_plan,
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )

    assert result.updated_big_plan.aspect_ref_id == aspect.ref_id
    assert result.updated_big_plan.chapter_ref_id == chapter.ref_id
    assert result.updated_big_plan.goal_ref_id == goal.ref_id
    async with world.uow() as uow:
        stored = await uow.get_for(InboxTask).load_by_id(task.ref_id)
    assert stored.version == task.version


async def test_a_chapter_or_goal_must_be_of_the_aspect(world: World) -> None:
    """The big plan's, or the one it moves to."""
    big_plan = await a_big_plan(world)
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)

    with pytest.raises(InputValidationError, match="Chapter does not belong"):
        await _update(world, big_plan, chapter_ref_id=chapter.ref_id)
    with pytest.raises(InputValidationError, match="Goal does not belong"):
        await _update(world, big_plan, goal_ref_id=goal.ref_id)


async def test_what_it_keeps_must_be_of_the_aspect_it_moves_to(world: World) -> None:
    """Its chapter and goal are not left behind in the old one."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    big_plan = await a_big_plan(
        world,
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )
    root = await the_root_aspect(world)

    with pytest.raises(InputValidationError, match="Chapter does not belong"):
        await _update(world, big_plan, aspect_ref_id=root.ref_id)
    with pytest.raises(InputValidationError, match="Goal does not belong"):
        await _update(world, big_plan, aspect_ref_id=root.ref_id, chapter_ref_id=None)


async def test_without_a_life_plan_it_cannot_be_moved_in_one(world: World) -> None:
    """But it can be taken out of a chapter."""
    big_plan = await a_big_plan(world)
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _update(world, big_plan, aspect_ref_id=EntityId("1"))
    with pytest.raises(UnavailableForContextError):
        await _update(world, big_plan, chapter_ref_id=EntityId("1"))
    with pytest.raises(UnavailableForContextError):
        await _update(world, big_plan, goal_ref_id=EntityId("1"))
    await _update(world, big_plan, chapter_ref_id=None)


async def test_a_big_plan_moves_to_a_chapter_and_out_of_a_goal(world: World) -> None:
    """Of the aspect it is in."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    big_plan = await a_big_plan(
        world, aspect_ref_id=aspect.ref_id, goal_ref_id=goal.ref_id
    )

    await _update(world, big_plan, chapter_ref_id=chapter.ref_id)
    result = await _update(world, big_plan, goal_ref_id=None)

    assert result.updated_big_plan.chapter_ref_id == chapter.ref_id
    assert result.updated_big_plan.goal_ref_id is None


async def test_a_big_plan_cannot_depend_on_itself(world: World) -> None:
    """Directly."""
    big_plan = await a_big_plan(world)

    with pytest.raises(InputValidationError, match="cannot depend on itself"):
        await _update(world, big_plan, dependency_ref_ids=[big_plan.ref_id])


async def test_dependencies_cannot_go_round_in_a_cycle(world: World) -> None:
    """Nothing is saved when they would."""
    first = await a_big_plan(world, "First")
    second = await a_big_plan(world, "Second", dependency_ref_ids=[first.ref_id])

    with pytest.raises(InputValidationError, match="have cycles"):
        await _update(world, first, dependency_ref_ids=[second.ref_id])

    async with world.uow() as uow:
        stored = await uow.get_for(BigPlan).load_by_id(first.ref_id)
    assert stored.dependency_ref_ids == []


async def test_only_new_dependencies_are_checked(world: World) -> None:
    """An old one since archived can stay; a new archived one cannot be added."""
    old = await a_big_plan(world, "Old")
    new = await a_big_plan(world, "New")
    big_plan = await a_big_plan(world, dependency_ref_ids=[old.ref_id])
    async with world.uow() as uow:
        for archived in (old, new):
            await uow.get_for(BigPlan).save(
                archived.mark_archived(world.domain_context(), _USER)
            )

    result = await _update(world, big_plan, dependency_ref_ids=[old.ref_id, old.ref_id])

    assert result.updated_big_plan.dependency_ref_ids == [old.ref_id]
    with pytest.raises(InputValidationError, match="could not be found"):
        await _update(world, big_plan, dependency_ref_ids=[new.ref_id])


async def test_a_writer_can_change_it_but_not_move_it_out(world: World) -> None:
    """Not into an aspect of the writer's own; a reader cannot change it at all."""
    bob, bobs_workspace_ref_id = await world.sign_up(
        EmailAddress("bob@example.com"), name="Bob"
    )
    carol = await another_user(world, "Carol", "carol@example.com")
    big_plan = await a_big_plan(world)
    await invite(world, big_plan_link(big_plan), bob, level=AccessLevel.WRITER)
    await invite(world, big_plan_link(big_plan), carol, level=AccessLevel.READER)
    bobs_aspect = await an_aspect(
        world,
        "Bob's",
        parent=await the_root_aspect(world, bobs_workspace_ref_id),
        as_user=bob,
    )

    result = await _update(world, big_plan, name=BigPlanName("Move flat"), as_user=bob)

    assert result.updated_big_plan.name == BigPlanName("Move flat")
    with pytest.raises(InputValidationError, match="not in the workspace"):
        await _update(world, big_plan, aspect_ref_id=bobs_aspect.ref_id, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, big_plan, name=BigPlanName("Mine"), as_user=carol)
