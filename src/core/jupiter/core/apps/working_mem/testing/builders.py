"""Builders for the working memory of a `World`."""

from jupiter.core.apps.working_mem.collection import WorkingMemCollection
from jupiter.core.apps.working_mem.root import WorkingMem, WorkingMemRepository
from jupiter.core.common.sub.inbox_tasks.collection import InboxTaskCollection
from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.timestamp import Timestamp


async def the_collection(world: World) -> WorkingMemCollection:
    """The working memory of the world's workspace, made with it."""
    async with world.uow() as uow:
        return await uow.get_for(WorkingMemCollection).load_by_parent(
            world.workspace_ref_id
        )


async def the_working_mem(world: World) -> WorkingMem:
    """The current working memory entry of the world's workspace."""
    collection = await the_collection(world)
    async with world.uow() as uow:
        return await uow.get(WorkingMemRepository).load_the_working_mem(
            collection.ref_id
        )


async def store_working_mem(world: World, at: Timestamp) -> WorkingMem:
    """Another working memory entry, stored as made at a time, which is one too many."""
    collection = await the_collection(world)
    async with world.uow() as uow:
        return await uow.get_for(WorkingMem).create(
            WorkingMem.new_working_mem(make_domain_context(at), collection.ref_id)
        )


async def store_cleanup_task(world: World, right_now: Timestamp) -> InboxTask:
    """A task to clean up the working memory, made for a time, a weekly one."""
    collection = await the_collection(world)
    async with world.uow() as uow:
        inbox_task_collection = await uow.get_for(InboxTaskCollection).load_by_parent(
            world.workspace_ref_id
        )
        return await uow.get_for(InboxTask).create(
            InboxTask.new_inbox_task_for_working_mem_cleanup(
                make_domain_context(right_now),
                inbox_task_collection_ref_id=inbox_task_collection.ref_id,
                name=InboxTaskName("Cleanup WorkingMem.txt Week"),
                due_date=ADate.from_str("2026-06-21"),
                working_mem_collection_ref_id=collection.ref_id,
                recurring_task_timeline="2026,Q2,Jun,W25",
                recurring_task_gen_right_now=right_now,
            )
        )
