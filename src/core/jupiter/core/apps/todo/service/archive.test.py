"""Tests for the service that archives a todo task."""

from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.apps.todo.service.archive import TodoTaskArchiveService
from jupiter.core.apps.todo.testing.builders import a_todo, todo_link
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _archive(world: World, ref_id: EntityId) -> TodoTask:
    async with world.uow() as uow:
        task = await uow.get_for(TodoTask).load_by_id(ref_id, allow_archived=True)
        return await TodoTaskArchiveService().do_it(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            task,
            JupiterArchivalReason.USER,
        )


async def test_the_todo_task_goes_with_all_it_owns(world: World) -> None:
    """Its inbox task, note, tags, contacts and location are archived with it."""
    created = await a_todo(world)
    await dress_up(world, todo_link(created.new_todo_task), publish=True)

    archived = await _archive(world, created.new_todo_task.ref_id)

    assert archived.archived
    assert archived.archival_reason == JupiterArchivalReason.USER.value
    assert await what_hangs_off(world, todo_link(created.new_todo_task)) == {
        "inbox_tasks": [True],
        "notes": [True],
        "tag_links": [True],
        "contact_links": [True],
        "location_links": [True],
        "publish_entities": [True],
    }


async def test_a_bare_todo_task_is_archived_too(world: World) -> None:
    """Nothing hanging off it is needed."""
    created = await a_todo(world)

    await _archive(world, created.new_todo_task.ref_id)

    hanging = await what_hangs_off(world, todo_link(created.new_todo_task))
    assert hanging["inbox_tasks"] == [True]
    assert hanging["notes"] == []


async def test_archiving_twice_changes_nothing(world: World) -> None:
    """An archived todo task is given back as it is."""
    created = await a_todo(world)
    first = await _archive(world, created.new_todo_task.ref_id)

    second = await _archive(world, created.new_todo_task.ref_id)

    assert second == first
