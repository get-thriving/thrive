"""Tests for the service that removes a todo task."""

import pytest
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.apps.todo.service.remove import TodoTaskRemoveService
from jupiter.core.apps.todo.testing.builders import a_todo, todo_link
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.storage.repository import EntityNotFoundError


async def _remove(world: World, ref_id: EntityId) -> None:
    async with world.uow() as uow:
        task = await uow.get_for(TodoTask).load_by_id(ref_id, allow_archived=True)
        await TodoTaskRemoveService().do_it(
            world.domain_context(), uow, NoOpProgressReporter(), task
        )


async def test_the_todo_task_goes_with_all_it_owns(world: World) -> None:
    """Its inbox task, note, tags, contacts and location are removed with it."""
    created = await a_todo(world)
    await dress_up(world, todo_link(created.new_todo_task), publish=True)

    await _remove(world, created.new_todo_task.ref_id)

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(TodoTask).load_by_id(
                created.new_todo_task.ref_id, allow_archived=True
            )
    assert await what_hangs_off(world, todo_link(created.new_todo_task)) == {
        "inbox_tasks": [],
        "notes": [],
        "tag_links": [],
        "contact_links": [],
        "location_links": [],
        "publish_entities": [],
    }


async def test_other_todo_tasks_stay(world: World) -> None:
    """Only the one removed goes."""
    gone = await a_todo(world, "Buy milk")
    kept = await a_todo(world, "Buy bread")
    await dress_up(world, todo_link(kept.new_todo_task), publish=True)

    await _remove(world, gone.new_todo_task.ref_id)

    assert await what_hangs_off(world, todo_link(kept.new_todo_task)) == {
        "inbox_tasks": [False],
        "notes": [False],
        "tag_links": [False],
        "contact_links": [False],
        "location_links": [False],
        "publish_entities": [False],
    }
