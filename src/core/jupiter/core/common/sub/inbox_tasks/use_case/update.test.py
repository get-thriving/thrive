"""Tests for changing an inbox task."""

from typing import Any

import pytest
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    streak_marks_of,
    tasks_of,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.common.sub.inbox_tasks.root import (
    CannotModifyGeneratedTaskError,
    InboxTask,
)
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan,
    a_big_plan_task,
    a_chore_task,
    a_todo_task,
)
from jupiter.core.common.sub.inbox_tasks.use_case.update import (
    InboxTaskUpdateArgs,
    InboxTaskUpdateResult,
    InboxTaskUpdateUseCase,
)
from jupiter.core.features import UserFeature, WorkspaceFeature
from jupiter.core.gamification.testing.builders import entries_of
from jupiter.core.testing.world import World
from jupiter.core.users.use_case.change_feature_flags import (
    UserChangeFeatureFlagsArgs,
    UserChangeFeatureFlagsUseCase,
)
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError


async def _update(
    world: World,
    task: InboxTask,
    *,
    as_user: EntityId | None = None,
    **changes: Any,
) -> InboxTaskUpdateResult:
    fields: dict[str, UpdateAction[Any]] = {
        field: UpdateAction.do_nothing()
        for field in (
            "name",
            "status",
            "is_key",
            "eisen",
            "difficulty",
            "actionable_date",
            "due_date",
        )
    }
    fields.update(
        {key: UpdateAction.change_to(value) for key, value in changes.items()}
    )
    return await world.execute(
        InboxTaskUpdateUseCase,
        InboxTaskUpdateArgs(ref_id=task.ref_id, **fields),
        as_user=as_user,
    )


async def test_the_user_changes_their_own_task(world: World) -> None:
    """And it is stored, marked done at the world's time."""
    task = await a_todo_task(world)

    result = await _update(
        world,
        task,
        name=InboxTaskName("Buy oat milk"),
        status=InboxTaskStatus.DONE,
        due_date=ADate.from_str("2026-07-01"),
    )

    async with world.uow() as uow:
        stored = await uow.get_for(InboxTask).load_by_id(task.ref_id)
    assert stored == result.updated_inbox_task
    assert stored.name == InboxTaskName("Buy oat milk")
    assert stored.completed_time == world.time.get_current_time()
    assert stored.due_date == ADate.from_str("2026-07-01")
    assert result.updated_big_plan_stats is None


async def test_a_generated_task_keeps_what_its_source_says(world: World) -> None:
    """Its status is the user's to change."""
    task = await a_chore_task(world)

    with pytest.raises(CannotModifyGeneratedTaskError):
        await _update(world, task, name=InboxTaskName("Other"))
    result = await _update(world, task, status=InboxTaskStatus.IN_PROGRESS)

    assert result.updated_inbox_task.status is InboxTaskStatus.IN_PROGRESS


async def test_finishing_a_big_plans_task_counts_in_its_stats(world: World) -> None:
    """And taking it back uncounts it."""
    big_plan = await a_big_plan(world)
    task = await a_big_plan_task(world, big_plan)

    done = await _update(world, task, status=InboxTaskStatus.DONE)
    undone = await _update(world, task, status=InboxTaskStatus.IN_PROGRESS)

    assert done.updated_big_plan_stats is not None
    assert done.updated_big_plan_stats.completed_inbox_tasks_cnt == 1
    assert undone.updated_big_plan_stats is not None
    assert undone.updated_big_plan_stats.completed_inbox_tasks_cnt == 0


async def test_a_big_plans_task_needs_big_plans_on(world: World) -> None:
    """In the workspace."""
    big_plan = await a_big_plan(world)
    task = await a_big_plan_task(world, big_plan)
    await world.set_workspace_feature(WorkspaceFeature.BIG_PLANS, False)

    with pytest.raises(UnavailableForContextError):
        await _update(world, task, status=InboxTaskStatus.DONE)


async def test_another_user_cannot_change_my_task(world: World) -> None:
    """Not without its source being shared with them."""
    task = await a_todo_task(world)
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, task, status=InboxTaskStatus.DONE, as_user=bob)


async def test_finishing_a_task_scores_when_gamification_is_on(world: World) -> None:
    """Off, nothing is scored."""
    off = await _update(world, await a_todo_task(world), status=InboxTaskStatus.DONE)
    await world.execute(
        UserChangeFeatureFlagsUseCase,
        UserChangeFeatureFlagsArgs(feature_flags={UserFeature.GAMIFICATION}),
    )

    on = await _update(
        world, await a_todo_task(world, "Call the bank"), status=InboxTaskStatus.DONE
    )

    assert off.record_score_result is None
    assert off.record_streak_result is None
    assert on.record_score_result is not None
    assert on.record_streak_result is not None
    assert on.record_streak_result.has_new_any_task_day
    assert len(await entries_of(world)) == 1


async def test_a_habits_task_marks_its_streak(world: World) -> None:
    """Each day of the week of a weekly one."""
    habit = await a_habit(world)
    [task] = await tasks_of(world, habit)

    await _update(world, task, status=InboxTaskStatus.DONE)

    marks = await streak_marks_of(world, habit)
    assert len(marks) == 7
    assert all(mark.statuses == {task.ref_id: InboxTaskStatus.DONE} for mark in marks)


async def test_a_big_plans_task_changed_otherwise_leaves_its_stats(
    world: World,
) -> None:
    """Only finishing it, or taking that back, counts."""
    big_plan = await a_big_plan(world)
    task = await a_big_plan_task(world, big_plan)

    result = await _update(world, task, name=InboxTaskName("Book the flights"))

    assert result.updated_big_plan_stats is not None
    assert result.updated_big_plan_stats.completed_inbox_tasks_cnt == 0
