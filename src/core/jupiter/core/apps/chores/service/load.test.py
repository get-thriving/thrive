"""Tests for loading a chore with what hangs off it."""

from typing import Any

from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.service.load import ChoreLoadService
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    tasks_of,
)
from jupiter.core.apps.chores.testing.dressed_up import a_dressed_up_chore
from jupiter.core.apps.life_plan.testing.builders import the_root_aspect
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.inbox_tasks.root import InboxTask, InboxTaskRepository
from jupiter.core.common.sub.inbox_tasks.testing.builders import store_chore_task
from jupiter.core.testing.world import World
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME


async def _load(world: World, chore: Chore, **options: Any) -> Any:
    async with world.uow() as uow:
        return await ChoreLoadService().do_it(
            uow, world.workspace_ref_id, chore, **options
        )


async def _archive_task(world: World, task: InboxTask) -> None:
    async with world.uow() as uow:
        await uow.get_for(InboxTask).save(
            task.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )


async def test_a_bare_chore_is_loaded(world: World) -> None:
    """In the root aspect, with its task for the week and no access status."""
    chore = await a_chore(world)

    result = await _load(world, chore)

    assert result.chore == chore
    assert result.aspect == await the_root_aspect(world)
    assert (result.stack, result.chapter, result.goal) == (None, None, None)
    assert (result.location, result.note, result.publish_entity) == (None, None, None)
    assert (result.tags, result.contacts, result.time_event_blocks) == ([], [], [])
    assert len(result.inbox_tasks) == 1
    assert result.inbox_tasks_total_cnt == 1
    assert result.inbox_tasks_page_size == InboxTaskRepository.PAGE_SIZE
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is None


async def test_a_chore_is_loaded_with_what_hangs_off_it(world: World) -> None:
    """Its stack, time blocks, links, note, publishing, and the asker's access."""
    chore = await a_dressed_up_chore(world)
    stack = await a_chore_stack(world, "Saturday cleaning", chore)

    result = await _load(world, chore, user_ref_id=world.user_ref_id)

    assert result.stack is not None
    assert result.stack.ref_id == stack.ref_id
    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert [str(contact.name) for contact in result.contacts] == ["Grace"]
    assert result.location is not None
    assert result.note is not None
    assert len(result.time_event_blocks) == 1
    assert result.publish_entity is not None
    assert result.access_status is not None
    assert result.access_status.user_ref_id == world.user_ref_id


async def test_its_publishing_can_be_left_out(world: World) -> None:
    """As a public page does, which has no use for it."""
    chore = await a_dressed_up_chore(world)

    result = await _load(world, chore, include_publish_entity=False)

    assert result.publish_entity is None


async def test_the_task_count_takes_in_the_archived_tasks_the_pages_show(
    world: World,
) -> None:
    """The pages hold archived tasks, so the count must too, or they run out early."""
    chore = await a_chore(world)
    (this_week,) = await tasks_of(world, chore)
    await _archive_task(world, this_week)

    result = await _load(world, chore)

    assert [it.ref_id for it in result.inbox_tasks] == [this_week.ref_id]
    assert result.inbox_tasks_total_cnt == 1


async def test_the_pages_start_where_asked(world: World) -> None:
    """Newest first, a page at a time."""
    chore = await a_chore(world)
    for minutes in range(1, InboxTaskRepository.PAGE_SIZE + 2):
        await store_chore_task(
            world, chore.ref_id, at=DEFAULT_TEST_TIME.add_minutes(minutes)
        )

    first = await _load(world, chore)
    second = await _load(
        world, chore, inbox_task_retrieve_offset=InboxTaskRepository.PAGE_SIZE
    )

    assert len(first.inbox_tasks) == InboxTaskRepository.PAGE_SIZE
    assert len(second.inbox_tasks) == 2
    assert first.inbox_tasks_total_cnt == InboxTaskRepository.PAGE_SIZE + 2


async def test_active_tasks_are_all_given_without_pages(world: World) -> None:
    """For the time plan's activity panel: what is still to do, archived left out."""
    chore = await a_chore(world)
    for minutes in range(1, InboxTaskRepository.PAGE_SIZE + 2):
        await store_chore_task(
            world, chore.ref_id, at=DEFAULT_TEST_TIME.add_minutes(minutes)
        )
    await store_chore_task(
        world,
        chore.ref_id,
        at=DEFAULT_TEST_TIME.add_minutes(100),
        completed_at=DEFAULT_TEST_TIME.add_minutes(101),
    )
    (*_, this_week) = await tasks_of(world, chore)
    await _archive_task(world, this_week)

    result = await _load(world, chore, only_active_inbox_tasks=True)

    assert len(result.inbox_tasks) == InboxTaskRepository.PAGE_SIZE + 1
    assert result.inbox_tasks_total_cnt == InboxTaskRepository.PAGE_SIZE + 1


async def test_an_archived_chore_comes_with_its_archived_stack(world: World) -> None:
    """When archived ones are asked for."""
    chore = await a_chore(world)
    stack = await a_chore_stack(world, "Saturday cleaning", chore)
    async with world.uow() as uow:
        await uow.get_for(Chore).save(
            (await uow.get_for(Chore).load_by_id(chore.ref_id)).mark_archived(
                world.domain_context(), JupiterArchivalReason.USER
            )
        )

    result = await _load(world, chore, allow_archived=True)

    assert result.chore.archived
    assert result.stack is not None
    assert result.stack.ref_id == stack.ref_id
