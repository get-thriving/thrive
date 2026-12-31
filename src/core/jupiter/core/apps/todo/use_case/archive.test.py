"""Tests for archiving a todo task."""

import pytest
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.apps.todo.testing.builders import (
    a_todo,
    todo_link,
)
from jupiter.core.apps.todo.use_case.archive import (
    TodoTaskArchiveArgs,
    TodoTaskArchiveUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World


async def test_a_todo_task_is_archived_with_all_it_owns(world: World) -> None:
    """By the user, and everything hanging off it goes too."""
    created = await a_todo(world)
    await dress_up(world, todo_link(created.new_todo_task), publish=True)

    await world.execute(
        TodoTaskArchiveUseCase,
        TodoTaskArchiveArgs(ref_id=created.new_todo_task.ref_id),
    )

    async with world.uow() as uow:
        task = await uow.get_for(TodoTask).load_by_id(
            created.new_todo_task.ref_id, allow_archived=True
        )
    assert task.archived
    assert task.archival_reason == JupiterArchivalReason.USER.value
    hanging = await what_hangs_off(world, todo_link(created.new_todo_task))
    assert all(all(archived) for archived in hanging.values())


async def test_a_reader_cannot_archive_it(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    created = await a_todo(world)
    await invite(world, todo_link(created.new_todo_task), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TodoTaskArchiveUseCase,
            TodoTaskArchiveArgs(ref_id=created.new_todo_task.ref_id),
            as_user=bob,
        )
