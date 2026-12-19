"""Tests for archiving an inbox task."""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.service.archive import InboxTaskArchiveService
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_chore_task
from jupiter.core.testing.world import World


async def _reload(world: World, task: InboxTask) -> InboxTask:
    async with world.uow() as uow:
        return await uow.get_for(InboxTask).load_by_id(task.ref_id, allow_archived=True)


async def test_a_task_is_archived_for_the_reason_given(world: World) -> None:
    """And archiving it again keeps the first reason."""
    task = await a_chore_task(world)

    async with world.uow() as uow:
        await InboxTaskArchiveService().do_it(
            world.domain_context(), uow, task, JupiterArchivalReason.USER
        )
    archived = await _reload(world, task)
    async with world.uow() as uow:
        await InboxTaskArchiveService().do_it(
            world.domain_context(), uow, archived, JupiterArchivalReason.GC
        )

    again = await _reload(world, task)
    assert again.archived
    assert (
        again.get_archival_reason(JupiterArchivalReason) is JupiterArchivalReason.USER
    )
    assert again.version == archived.version
