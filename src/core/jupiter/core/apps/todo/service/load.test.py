"""Tests for the service that loads a todo task and what hangs off it."""

import pytest
from jupiter.core.apps.life_plan.testing.builders import a_chapter, a_goal, an_aspect
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.apps.todo.service.load import TodoTaskLoadResult, TodoTaskLoadService
from jupiter.core.apps.todo.testing.builders import a_todo, todo_link
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.testing.builders import store_todo_task
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


async def _load(
    world: World,
    ref_id: EntityId,
    *,
    user_ref_id: EntityId | None = None,
    allow_archived: bool = False,
) -> TodoTaskLoadResult:
    async with world.uow() as uow:
        task = await uow.get_for(TodoTask).load_by_id(ref_id, allow_archived=True)
        return await TodoTaskLoadService().do_it(
            uow,
            world.workspace_ref_id,
            task,
            user_ref_id=user_ref_id,
            allow_archived=allow_archived,
        )


async def test_a_bare_todo_task_loads_with_its_inbox_task(world: World) -> None:
    """Its aspect and owner are there, the rest is empty."""
    created = await a_todo(world)

    result = await _load(world, created.new_todo_task.ref_id)

    assert result.todo_task == created.new_todo_task
    assert result.inbox_task == created.new_inbox_task
    assert result.aspect.ref_id == created.new_todo_task.aspect_ref_id
    assert result.chapter is None
    assert result.goal is None
    assert result.tags == []
    assert result.contacts == []
    assert result.location is None
    assert result.note is None
    assert result.publish_entity is None
    assert result.time_event_blocks == []
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is None


async def test_everything_hanging_off_it_comes_along(world: World) -> None:
    """Its chapter, goal, tags, contacts, location, note and publish entity."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    created = await a_todo(
        world,
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )
    await dress_up(world, todo_link(created.new_todo_task))
    published = await publish_entity(world, todo_link(created.new_todo_task))

    result = await _load(
        world, created.new_todo_task.ref_id, user_ref_id=world.user_ref_id
    )

    assert result.aspect.ref_id == aspect.ref_id
    assert result.chapter is not None
    assert result.chapter.ref_id == chapter.ref_id
    assert result.goal is not None
    assert result.goal.ref_id == goal.ref_id
    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert [str(contact.name) for contact in result.contacts] == ["Grace"]
    assert result.location is not None
    assert str(result.location.name) == "Big Ben"
    assert result.note is not None
    assert result.publish_entity is not None
    assert result.publish_entity.ref_id == published.ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER


async def test_a_todo_task_without_an_inbox_task_is_refused(world: World) -> None:
    """It always has one, so one gone missing is an error."""
    created = await a_todo(world)
    async with world.uow() as uow:
        await uow.get_for(InboxTask).remove(
            world.domain_context(), created.new_inbox_task.ref_id
        )

    with pytest.raises(InputValidationError, match="No inbox task"):
        await _load(world, created.new_todo_task.ref_id)


async def test_a_todo_task_with_two_inbox_tasks_is_refused(world: World) -> None:
    """It always has just one."""
    created = await a_todo(world)
    await store_todo_task(
        world, created.new_todo_task.ref_id, at=world.time.get_current_time()
    )

    with pytest.raises(InputValidationError, match="Multiple inbox tasks"):
        await _load(world, created.new_todo_task.ref_id)
