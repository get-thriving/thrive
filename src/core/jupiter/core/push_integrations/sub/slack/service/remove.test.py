"""Tests for the service that removes a Slack task."""

from jupiter.core.push_integrations.sub.slack.service.remove import (
    SlackTaskRemoveService,
)
from jupiter.core.push_integrations.sub.slack.task import SlackTask
from jupiter.core.push_integrations.testing.builders import (
    a_slack_task,
    inbox_tasks_of,
    with_push_integrations,
)
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_the_task_goes_with_its_inbox_tasks(world: World) -> None:
    """Other tasks stay."""
    await with_push_integrations(world)
    task = await a_slack_task(world)
    other = await a_slack_task(world, "Can you review the budget?")

    async with world.uow() as uow:
        await SlackTaskRemoveService().do_it(
            world.domain_context(), uow, NoOpProgressReporter(), task
        )

    async with world.uow() as uow:
        try:
            await uow.get_for(SlackTask).load_by_id(task.ref_id, allow_archived=True)
            removed = False
        except EntityNotFoundError:
            removed = True
    assert removed
    assert await inbox_tasks_of(world, task) == []
    assert len(await inbox_tasks_of(world, other)) == 1
