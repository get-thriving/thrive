"""Tests for loading a todo task."""

import pytest
from jupiter.core.apps.todo.testing.builders import a_todo, todo_link
from jupiter.core.apps.todo.use_case.archive import (
    TodoTaskArchiveArgs,
    TodoTaskArchiveUseCase,
)
from jupiter.core.apps.todo.use_case.load import TodoTaskLoadArgs, TodoTaskLoadUseCase
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_todo_task_is_loaded_with_its_access(world: World) -> None:
    """And its inbox task and owner."""
    created = await a_todo(world)

    result = await world.execute(
        TodoTaskLoadUseCase,
        TodoTaskLoadArgs(ref_id=created.new_todo_task.ref_id, allow_archived=None),
    )

    assert result.todo_task == created.new_todo_task
    assert result.inbox_task == created.new_inbox_task
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER


async def test_an_archived_todo_task_is_loaded_only_when_asked_for(
    world: World,
) -> None:
    """With its archived inbox task."""
    created = await a_todo(world)
    await world.execute(
        TodoTaskArchiveUseCase,
        TodoTaskArchiveArgs(ref_id=created.new_todo_task.ref_id),
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            TodoTaskLoadUseCase,
            TodoTaskLoadArgs(ref_id=created.new_todo_task.ref_id, allow_archived=False),
        )
    result = await world.execute(
        TodoTaskLoadUseCase,
        TodoTaskLoadArgs(ref_id=created.new_todo_task.ref_id, allow_archived=True),
    )
    assert result.todo_task.archived
    assert result.inbox_task.archived


async def test_another_user_loads_my_todo_task_once_shared(world: World) -> None:
    """With the access they were given."""
    bob = await another_user(world)
    created = await a_todo(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TodoTaskLoadUseCase,
            TodoTaskLoadArgs(ref_id=created.new_todo_task.ref_id, allow_archived=None),
            as_user=bob,
        )

    await invite(world, todo_link(created.new_todo_task), bob)
    result = await world.execute(
        TodoTaskLoadUseCase,
        TodoTaskLoadArgs(ref_id=created.new_todo_task.ref_id, allow_archived=None),
        as_user=bob,
    )
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
