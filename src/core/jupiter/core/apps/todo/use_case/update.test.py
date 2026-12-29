"""Tests for changing a todo task."""

from typing import Any

import pytest
from jupiter.core.apps.life_plan.testing.builders import a_chapter, a_goal, an_aspect
from jupiter.core.apps.todo.name import TodoTaskName
from jupiter.core.apps.todo.testing.builders import a_todo, todo_link, todo_update_args
from jupiter.core.apps.todo.use_case.update import (
    TodoTaskUpdateResult,
    TodoTaskUpdateUseCase,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.scheduling_params import Schedulability
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import store_todo_task
from jupiter.core.features import UserFeature, WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.core.users.use_case.change_feature_flags import (
    UserChangeFeatureFlagsArgs,
    UserChangeFeatureFlagsUseCase,
)
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def _update(
    world: World, ref_id: EntityId, *, as_user: EntityId | None = None, **changes: Any
) -> TodoTaskUpdateResult:
    return await world.execute(
        TodoTaskUpdateUseCase, todo_update_args(ref_id, **changes), as_user=as_user
    )


async def test_the_todo_task_and_its_inbox_task_change_together(world: World) -> None:
    """The name goes to both, the rest to the inbox task."""
    created = await a_todo(world)

    result = await _update(
        world,
        created.new_todo_task.ref_id,
        name=InboxTaskName("Buy bread"),
        status=InboxTaskStatus.IN_PROGRESS,
        is_key=True,
        due_date=ADate.from_str("2026-06-20"),
        difficulty=Difficulty.HARD,
    )

    task, inbox_task = result.updated_todo_task, result.updated_inbox_task
    assert task.name == TodoTaskName("Buy bread")
    assert inbox_task.name == InboxTaskName("Buy bread")
    assert inbox_task.status == InboxTaskStatus.IN_PROGRESS
    assert inbox_task.working_time == world.time.get_current_time()
    assert inbox_task.is_key
    assert inbox_task.due_date == ADate.from_str("2026-06-20")
    assert inbox_task.difficulty == Difficulty.HARD
    async with world.uow() as uow:
        stored = await uow.get_for(InboxTask).load_by_id(inbox_task.ref_id)
    assert stored == inbox_task


async def test_doing_the_todo_task_scores_it(world: World) -> None:
    """As doing its inbox task does, and only the once."""
    await world.execute(
        UserChangeFeatureFlagsUseCase,
        UserChangeFeatureFlagsArgs(feature_flags={UserFeature.GAMIFICATION}),
    )
    created = await a_todo(world)

    result = await _update(
        world, created.new_todo_task.ref_id, status=InboxTaskStatus.DONE
    )
    again = await _update(
        world, created.new_todo_task.ref_id, name=InboxTaskName("Buy milk")
    )

    assert result.record_score_result is not None
    assert result.record_score_result.latest_task_score > 0
    assert again.record_score_result is None
    assert result.record_streak_result is not None
    assert result.record_streak_result.has_new_any_task_day
    assert again.record_streak_result is None


async def test_nothing_named_changes_nothing(world: World) -> None:
    """The todo task keeps its name and life plan place."""
    created = await a_todo(world)

    result = await _update(world, created.new_todo_task.ref_id)

    assert result.updated_todo_task.name == created.new_todo_task.name
    assert result.updated_todo_task.aspect_ref_id == created.new_todo_task.aspect_ref_id
    assert result.updated_inbox_task.status == InboxTaskStatus.NOT_STARTED


async def test_the_scheduling_follows_the_difficulty(world: World) -> None:
    """A new duration left out comes from the difficulty of the inbox task."""
    created = await a_todo(world, difficulty=Difficulty.EASY)

    result = await _update(
        world,
        created.new_todo_task.ref_id,
        schedulability=Schedulability.NOT_SCHEDULABLE,
    )
    assert (
        result.updated_todo_task.scheduling_params.schedulability
        == Schedulability.NOT_SCHEDULABLE
    )

    result = await _update(
        world,
        created.new_todo_task.ref_id,
        schedulability=Schedulability.SCHEDULABLE,
        scheduling_event_count=3,
    )
    params = result.updated_todo_task.scheduling_params
    assert params.schedulability == Schedulability.SCHEDULABLE
    assert params.event_count == 3
    assert params.event_duration_mins is not None


async def test_a_todo_task_moves_in_the_life_plan(world: World) -> None:
    """To another aspect, with a chapter and goal of it."""
    created = await a_todo(world)
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)

    result = await _update(
        world,
        created.new_todo_task.ref_id,
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )

    assert result.updated_todo_task.aspect_ref_id == aspect.ref_id
    assert result.updated_todo_task.chapter_ref_id == chapter.ref_id
    assert result.updated_todo_task.goal_ref_id == goal.ref_id


async def test_a_todo_task_moves_to_an_aspect_alone(world: World) -> None:
    """With neither a chapter nor a goal."""
    created = await a_todo(world)
    aspect = await an_aspect(world)

    result = await _update(
        world,
        created.new_todo_task.ref_id,
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=None,
        goal_ref_id=None,
    )

    assert result.updated_todo_task.aspect_ref_id == aspect.ref_id
    assert result.updated_todo_task.goal_ref_id is None


@pytest.mark.parametrize("what", ["chapter", "goal"])
async def test_a_chapter_or_goal_of_another_aspect_is_refused(
    world: World, what: str
) -> None:
    """They must belong to the todo task's aspect, the new one or the old."""
    work = await an_aspect(world, "Work")
    chapter = await a_chapter(world, work)
    goal = await a_goal(world, work)
    created = await a_todo(world)

    with pytest.raises(InputValidationError, match="does not belong to aspect"):
        await _update(
            world,
            created.new_todo_task.ref_id,
            **(
                {"chapter_ref_id": chapter.ref_id}
                if what == "chapter"
                else {"goal_ref_id": goal.ref_id}
            ),
        )


async def test_what_it_keeps_must_be_of_the_aspect_it_moves_to(world: World) -> None:
    """Its chapter and goal are not left behind in the old one."""
    work = await an_aspect(world, "Work")
    created = await a_todo(world)
    ref_id = created.new_todo_task.ref_id
    await _update(
        world,
        ref_id,
        aspect_ref_id=work.ref_id,
        chapter_ref_id=(await a_chapter(world, work)).ref_id,
        goal_ref_id=(await a_goal(world, work)).ref_id,
    )
    play = await an_aspect(world, "Play")

    with pytest.raises(InputValidationError, match="Chapter does not belong"):
        await _update(world, ref_id, aspect_ref_id=play.ref_id)
    with pytest.raises(InputValidationError, match="Goal does not belong"):
        await _update(world, ref_id, aspect_ref_id=play.ref_id, chapter_ref_id=None)


@pytest.mark.parametrize("what", ["aspect_ref_id", "chapter_ref_id", "goal_ref_id"])
async def test_without_the_life_plan_no_place_in_it_is_taken(
    world: World, what: str
) -> None:
    """A workspace that has it off cannot name an aspect, chapter or goal."""
    aspect = await an_aspect(world)
    created = await a_todo(world)
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _update(world, created.new_todo_task.ref_id, **{what: aspect.ref_id})


async def test_without_the_life_plan_a_place_can_still_be_cleared(
    world: World,
) -> None:
    """Taking the chapter and goal away names nothing in the life plan."""
    aspect = await an_aspect(world)
    created = await a_todo(
        world,
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=(await a_chapter(world, aspect)).ref_id,
        goal_ref_id=(await a_goal(world, aspect)).ref_id,
    )
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    result = await _update(
        world, created.new_todo_task.ref_id, chapter_ref_id=None, goal_ref_id=None
    )

    assert result.updated_todo_task.chapter_ref_id is None
    assert result.updated_todo_task.goal_ref_id is None
    assert result.updated_todo_task.aspect_ref_id == aspect.ref_id


async def test_a_writer_keeps_the_owners_place_in_the_life_plan(world: World) -> None:
    """They can change the rest, but not move it to an aspect of the owner's."""
    bob = await another_user(world)
    aspect = await an_aspect(world)
    created = await a_todo(world)
    await invite(world, todo_link(created.new_todo_task), bob, level=AccessLevel.WRITER)

    result = await _update(
        world,
        created.new_todo_task.ref_id,
        as_user=bob,
        name=InboxTaskName("Buy bread"),
        aspect_ref_id=created.new_todo_task.aspect_ref_id,
    )
    assert result.updated_todo_task.name == TodoTaskName("Buy bread")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(
            world,
            created.new_todo_task.ref_id,
            as_user=bob,
            aspect_ref_id=aspect.ref_id,
        )


async def test_another_user_cannot_change_my_todo_task(world: World) -> None:
    """Not without it being shared with them as a writer."""
    bob = await another_user(world)
    created = await a_todo(world)
    await invite(world, todo_link(created.new_todo_task), bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(
            world, created.new_todo_task.ref_id, as_user=bob, name=InboxTaskName("X")
        )


async def test_a_todo_task_without_an_inbox_task_is_refused(world: World) -> None:
    """It always has one."""
    created = await a_todo(world)
    async with world.uow() as uow:
        await uow.get_for(InboxTask).remove(
            world.domain_context(), created.new_inbox_task.ref_id
        )

    with pytest.raises(InputValidationError, match="No inbox task"):
        await _update(world, created.new_todo_task.ref_id)


async def test_a_todo_task_with_two_inbox_tasks_is_refused(world: World) -> None:
    """It always has just one."""
    created = await a_todo(world)
    await store_todo_task(
        world, created.new_todo_task.ref_id, at=world.time.get_current_time()
    )

    with pytest.raises(InputValidationError, match="Multiple inbox tasks"):
        await _update(world, created.new_todo_task.ref_id)
