"""Tests for the service that removes an email task."""

from jupiter.core.push_integrations.sub.email.service.remove import (
    EmailTaskRemoveService,
)
from jupiter.core.push_integrations.sub.email.task import EmailTask
from jupiter.core.push_integrations.testing.builders import (
    an_email_task,
    inbox_tasks_of,
    with_push_integrations,
)
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_the_task_goes_with_its_inbox_tasks(world: World) -> None:
    """Other tasks stay."""
    await with_push_integrations(world)
    task = await an_email_task(world)
    other = await an_email_task(world, "Dinner instead?")

    async with world.uow() as uow:
        await EmailTaskRemoveService().do_it(
            world.domain_context(), uow, NoOpProgressReporter(), task
        )

    async with world.uow() as uow:
        try:
            await uow.get_for(EmailTask).load_by_id(task.ref_id, allow_archived=True)
            removed = False
        except EntityNotFoundError:
            removed = True
    assert removed
    assert await inbox_tasks_of(world, task) == []
    assert len(await inbox_tasks_of(world, other)) == 1
