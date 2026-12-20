"""Tests for making a todo task."""

from typing import Any

import pytest
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
    the_root_aspect,
)
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.use_case.create import (
    TimePlanCreateArgs,
    TimePlanCreateUseCase,
)
from jupiter.core.apps.todo.testing.builders import a_todo, todo_link
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import Schedulability
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import status_of
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def _a_weekly_plan(world: World) -> EntityId:
    result = await world.execute(
        TimePlanCreateUseCase,
        TimePlanCreateArgs(
            right_now=ADate.from_str("2026-06-15"), period=RecurringTaskPeriod.WEEKLY
        ),
    )
    return result.new_time_plan.ref_id


async def test_a_todo_task_is_made_with_its_inbox_task(world: World) -> None:
    """In the root aspect, owned by its maker, with a task that is not started."""
    result = await a_todo(
        world,
        "Buy milk",
        is_key=True,
        eisen=Eisen.IMPORTANT,
        difficulty=Difficulty.HARD,
        due_date=ADate.from_str("2026-06-20"),
    )

    root = await the_root_aspect(world)
    task, inbox_task = result.new_todo_task, result.new_inbox_task
    assert str(task.name) == "Buy milk"
    assert task.aspect_ref_id == root.ref_id
    assert task.scheduling_params.schedulability == Schedulability.SCHEDULABLE
    assert inbox_task.owner == todo_link(task)
    assert str(inbox_task.name) == "Buy milk"
    assert inbox_task.status == InboxTaskStatus.NOT_STARTED
    assert inbox_task.is_key
    assert inbox_task.eisen == Eisen.IMPORTANT
    assert inbox_task.difficulty == Difficulty.HARD
    assert inbox_task.due_date == ADate.from_str("2026-06-20")
    assert result.new_time_plan_activity is None
    status = await status_of(world, todo_link(task), world.user_ref_id)
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_a_todo_task_can_be_placed_in_the_life_plan(world: World) -> None:
    """In an aspect, a chapter and a goal of it."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)

    result = await a_todo(
        world,
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )

    assert result.new_todo_task.aspect_ref_id == aspect.ref_id
    assert result.new_todo_task.chapter_ref_id == chapter.ref_id
    assert result.new_todo_task.goal_ref_id == goal.ref_id


@pytest.mark.parametrize("what", ["chapter", "goal"])
async def test_a_chapter_or_goal_of_another_aspect_is_refused(
    world: World, what: str
) -> None:
    """They must belong to the todo task's aspect."""
    health = await an_aspect(world, "Health")
    work = await an_aspect(world, "Work")
    chapter = await a_chapter(world, work)
    goal = await a_goal(world, work)
    overrides: dict[str, Any] = (
        {"chapter_ref_id": chapter.ref_id}
        if what == "chapter"
        else {"goal_ref_id": goal.ref_id}
    )

    with pytest.raises(InputValidationError, match="does not belong to aspect"):
        await a_todo(world, aspect_ref_id=health.ref_id, **overrides)


@pytest.mark.parametrize("what", ["aspect_ref_id", "chapter_ref_id", "goal_ref_id"])
async def test_without_the_life_plan_no_place_in_it_is_taken(
    world: World, what: str
) -> None:
    """A workspace that has it off cannot name an aspect, chapter or goal."""
    aspect = await an_aspect(world)
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    overrides: dict[str, Any] = {what: aspect.ref_id}

    with pytest.raises(UnavailableForContextError):
        await a_todo(world, **overrides)


async def test_without_the_life_plan_it_goes_in_the_root_aspect(world: World) -> None:
    """Which is still there behind the scenes."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    result = await a_todo(world)

    assert result.new_todo_task.aspect_ref_id == (await the_root_aspect(world)).ref_id


async def test_a_todo_task_can_be_planned_as_it_is_made(world: World) -> None:
    """An activity for it is added to the time plan named."""
    time_plan_ref_id = await _a_weekly_plan(world)

    result = await a_todo(
        world,
        time_plan_ref_id=time_plan_ref_id,
        time_plan_activity_kind=TimePlanActivityKind.FINISH,
        time_plan_activity_feasability=TimePlanActivityFeasability.MUST_DO,
    )

    activity = result.new_time_plan_activity
    assert activity is not None
    assert activity.time_plan.ref_id == time_plan_ref_id
    assert activity.target_ref_id == result.new_todo_task.ref_id
    assert activity.kind == TimePlanActivityKind.FINISH
    assert activity.feasability == TimePlanActivityFeasability.MUST_DO


@pytest.mark.parametrize(
    ("kind", "feasability", "missing"),
    [
        (None, TimePlanActivityFeasability.MUST_DO, "activity kind"),
        (TimePlanActivityKind.FINISH, None, "activity feasability"),
    ],
)
async def test_planning_needs_a_kind_and_a_feasability(
    world: World,
    kind: TimePlanActivityKind | None,
    feasability: TimePlanActivityFeasability | None,
    missing: str,
) -> None:
    """Without them the activity cannot be made."""
    time_plan_ref_id = await _a_weekly_plan(world)

    with pytest.raises(InputValidationError, match=missing):
        await a_todo(
            world,
            time_plan_ref_id=time_plan_ref_id,
            time_plan_activity_kind=kind,
            time_plan_activity_feasability=feasability,
        )


async def test_a_todo_task_that_is_not_schedulable_has_no_events(world: World) -> None:
    """The duration and count sent along are dropped."""
    result = await a_todo(
        world,
        schedulability=Schedulability.NOT_SCHEDULABLE,
        scheduling_event_duration_mins=30,
        scheduling_event_count=2,
    )

    params = result.new_todo_task.scheduling_params
    assert params.schedulability == Schedulability.NOT_SCHEDULABLE
    assert params.event_duration_mins is None
    assert params.event_count is None
