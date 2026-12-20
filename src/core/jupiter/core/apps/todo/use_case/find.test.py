"""Tests for finding todo tasks."""

from typing import Any

import pytest
from jupiter.core.apps.life_plan.testing.builders import a_chapter, a_goal, an_aspect
from jupiter.core.apps.todo.testing.builders import (
    a_todo,
    todo_link,
    todo_update_args,
)
from jupiter.core.apps.todo.use_case.archive import (
    TodoTaskArchiveArgs,
    TodoTaskArchiveUseCase,
)
from jupiter.core.apps.todo.use_case.find import (
    TodoTaskFindArgs,
    TodoTaskFindResult,
    TodoTaskFindUseCase,
)
from jupiter.core.apps.todo.use_case.update import TodoTaskUpdateUseCase
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError


def _args(**overrides: Any) -> TodoTaskFindArgs:
    fields: dict[str, Any] = {
        "allow_archived": None,
        "filter_finished_after": None,
        "include_tags": None,
        "include_contacts": None,
        "include_locations": None,
        "include_notes": None,
        "include_life_plan": None,
        "include_inbox_tasks": None,
        "filter_ref_ids": None,
        "filter_aspect_ref_ids": None,
    }
    fields.update(overrides)
    return TodoTaskFindArgs(**fields)


async def _find(
    world: World, *, as_user: EntityId | None = None, **overrides: Any
) -> TodoTaskFindResult:
    return await world.execute(TodoTaskFindUseCase, _args(**overrides), as_user=as_user)


def _names(result: TodoTaskFindResult) -> list[str]:
    return sorted(str(entry.todo_task.name) for entry in result.entries)


async def _finish(
    world: World, ref_id: EntityId, status: InboxTaskStatus = InboxTaskStatus.DONE
) -> None:
    await world.execute(TodoTaskUpdateUseCase, todo_update_args(ref_id, status=status))


async def test_only_the_todo_tasks_are_found_by_default(world: World) -> None:
    """With their owner and access, but nothing else hanging off them."""
    created = await a_todo(world)
    await dress_up(world, todo_link(created.new_todo_task))

    result = await _find(world)

    (entry,) = result.entries
    assert entry.todo_task == created.new_todo_task
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.access_level == AccessLevel.OWNER
    assert entry.inbox_task is None
    assert entry.note is None
    assert entry.aspect is None
    assert entry.chapter is None
    assert entry.goal is None
    assert entry.tags == []
    assert entry.contacts == []
    assert entry.location is None


async def test_what_hangs_off_them_comes_when_asked_for(world: World) -> None:
    """Inbox task, note, life plan, tags, contacts and location."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    dressed = await a_todo(
        world,
        "Dressed",
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )
    await dress_up(world, todo_link(dressed.new_todo_task))
    await a_todo(world, "Bare")

    result = await _find(
        world,
        include_tags=True,
        include_contacts=True,
        include_locations=True,
        include_notes=True,
        include_life_plan=True,
        include_inbox_tasks=True,
    )

    by_name = {str(entry.todo_task.name): entry for entry in result.entries}
    entry = by_name["Dressed"]
    assert entry.inbox_task == dressed.new_inbox_task
    assert entry.note is not None
    assert entry.aspect is not None
    assert entry.aspect.ref_id == aspect.ref_id
    assert entry.chapter is not None
    assert entry.chapter.ref_id == chapter.ref_id
    assert entry.goal is not None
    assert entry.goal.ref_id == goal.ref_id
    assert [str(tag.name) for tag in entry.tags] == ["home"]
    assert [str(contact.name) for contact in entry.contacts] == ["Grace"]
    assert entry.location is not None
    bare = by_name["Bare"]
    assert bare.inbox_task is not None
    assert bare.note is None
    assert bare.chapter is None
    assert bare.goal is None
    assert bare.tags == []
    assert bare.contacts == []
    assert bare.location is None


async def test_archived_todo_tasks_are_found_only_when_asked_for(world: World) -> None:
    """Otherwise they are left out."""
    gone = await a_todo(world, "Gone")
    await a_todo(world, "Kept")
    await world.execute(
        TodoTaskArchiveUseCase, TodoTaskArchiveArgs(ref_id=gone.new_todo_task.ref_id)
    )

    assert _names(await _find(world)) == ["Kept"]
    assert _names(await _find(world, allow_archived=True)) == ["Gone", "Kept"]


async def test_todo_tasks_are_found_by_id_and_aspect(world: World) -> None:
    """Each filter narrows what is found."""
    health = await an_aspect(world, "Health")
    first = await a_todo(world, "First")
    await a_todo(world, "Second", aspect_ref_id=health.ref_id)

    by_id = await _find(world, filter_ref_ids=[first.new_todo_task.ref_id])
    by_aspect = await _find(world, filter_aspect_ref_ids=[health.ref_id])

    assert _names(by_id) == ["First"]
    assert _names(by_aspect) == ["Second"]
    assert _names(await _find(world, filter_ref_ids=[])) == []


async def test_without_the_life_plan_aspects_cannot_filter(world: World) -> None:
    """There are none to speak of."""
    health = await an_aspect(world)
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _find(world, filter_aspect_ref_ids=[health.ref_id])


async def test_only_the_todo_tasks_finished_since_are_found(world: World) -> None:
    """Done or not done, at or after the time, archived ones when asked for."""
    early = await a_todo(world, "Early")
    done = await a_todo(world, "Done")
    not_done = await a_todo(world, "Not done")
    archived = await a_todo(world, "Archived")
    await a_todo(world, "Open")
    await _finish(world, early.new_todo_task.ref_id)
    world.time.advance(days=1)
    since = world.time.get_current_time()
    await _finish(world, done.new_todo_task.ref_id)
    await _finish(world, not_done.new_todo_task.ref_id, InboxTaskStatus.NOT_DONE)
    await _finish(world, archived.new_todo_task.ref_id)
    await world.execute(
        TodoTaskArchiveUseCase,
        TodoTaskArchiveArgs(ref_id=archived.new_todo_task.ref_id),
    )

    result = await _find(world, filter_finished_after=since, include_inbox_tasks=True)
    with_archived = await _find(world, filter_finished_after=since, allow_archived=True)
    one = await _find(
        world,
        filter_finished_after=since,
        filter_ref_ids=[done.new_todo_task.ref_id],
    )

    assert _names(result) == ["Done", "Not done"]
    assert all(
        entry.inbox_task is not None and entry.inbox_task.status.is_completed
        for entry in result.entries
    )
    assert _names(with_archived) == ["Archived", "Done", "Not done"]
    assert _names(one) == ["Done"]


async def test_nothing_finished_since_finds_nothing(world: World) -> None:
    """Open todo tasks are not finished."""
    await a_todo(world)

    result = await _find(world, filter_finished_after=world.time.get_current_time())

    assert result.entries == []


async def test_finished_todo_tasks_shared_with_me_are_found(world: World) -> None:
    """Through what was shared with me, but not what was not."""
    bob = await another_user(world)
    shared = await a_todo(world, "Shared")
    await a_todo(world, "Private")
    since = world.time.get_current_time()
    await invite(world, todo_link(shared.new_todo_task), bob)
    for entry in (await _find(world)).entries:
        await _finish(world, entry.todo_task.ref_id)

    result = await _find(world, as_user=bob, filter_finished_after=since)

    (entry,) = result.entries
    assert str(entry.todo_task.name) == "Shared"
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.access_level == AccessLevel.READER


async def test_another_users_todo_tasks_are_found_once_shared(world: World) -> None:
    """Not before."""
    bob = await another_user(world)
    created = await a_todo(world)

    assert (await _find(world, as_user=bob)).entries == []

    await invite(world, todo_link(created.new_todo_task), bob)

    (entry,) = (await _find(world, as_user=bob)).entries
    assert entry.todo_task.ref_id == created.new_todo_task.ref_id
    assert entry.owner.ref_id == world.user_ref_id
