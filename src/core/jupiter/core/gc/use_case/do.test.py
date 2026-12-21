"""Tests for running garbage collection."""

import pytest
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_todo_task,
    put_task_in_status,
)
from jupiter.core.gc.use_case.do import GCDoArgs, GCDoUseCase
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError


async def _todo_archived(world: World, ref_id: EntityId) -> bool:
    async with world.uow() as uow:
        todo = await uow.get_for(TodoTask).load_by_id(ref_id, allow_archived=True)
    return todo.archived


async def test_all_the_workspace_has_on_is_collected(world: World) -> None:
    """When no targets are given."""
    task = await a_todo_task(world)
    await put_task_in_status(world, task, InboxTaskStatus.DONE)

    await world.execute(GCDoUseCase, GCDoArgs(gc_targets=None))

    assert await _todo_archived(world, task.owner.ref_id)


async def test_only_what_the_user_asked_for_is_collected(world: World) -> None:
    """In their own workspace only."""
    task = await a_todo_task(world)
    await put_task_in_status(world, task, InboxTaskStatus.DONE)
    bob = await another_user(world, "Bob")

    await world.execute(GCDoUseCase, GCDoArgs(gc_targets=[SyncTarget.BIG_PLANS]))
    await world.execute(GCDoUseCase, GCDoArgs(gc_targets=None), as_user=bob)

    assert not await _todo_archived(world, task.owner.ref_id)


async def test_a_target_the_workspace_does_not_have_is_refused(world: World) -> None:
    """Slack tasks are never on."""
    with pytest.raises(UnavailableForContextError, match="slack-tasks"):
        await world.execute(GCDoUseCase, GCDoArgs(gc_targets=[SyncTarget.SLACK_TASKS]))
