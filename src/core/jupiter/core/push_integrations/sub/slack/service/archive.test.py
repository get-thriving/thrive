"""Tests for the service that archives a Slack task."""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.push_integrations.sub.slack.service.archive import (
    SlackTaskArchiveService,
)
from jupiter.core.push_integrations.sub.slack.task import SlackTask
from jupiter.core.push_integrations.testing.builders import (
    a_slack_task,
    inbox_tasks_of,
    with_push_integrations,
)
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _archive(world: World, task: SlackTask) -> list[str]:
    async with world.uow() as uow:
        stored = await uow.get_for(SlackTask).load_by_id(
            task.ref_id, allow_archived=True
        )
        result = await SlackTaskArchiveService().do_it(
            world.domain_context(),
            uow,
            NoOpProgressReporter(),
            stored,
            JupiterArchivalReason.USER,
        )
    return [str(t.ref_id) for t in result.archived_inbox_tasks]


async def test_the_task_and_its_live_inbox_tasks_are_archived(world: World) -> None:
    """And those are reported."""
    await with_push_integrations(world)
    task = await a_slack_task(world)
    [inbox_task] = await inbox_tasks_of(world, task)

    archived = await _archive(world, task)

    assert archived == [str(inbox_task.ref_id)]
    assert [t.archived for t in await inbox_tasks_of(world, task)] == [True]
    async with world.uow() as uow:
        stored = await uow.get_for(SlackTask).load_by_id(
            task.ref_id, allow_archived=True
        )
    assert stored.archived
    assert stored.archival_reason == JupiterArchivalReason.USER.value


async def test_an_archived_task_is_left_alone(world: World) -> None:
    """Nothing more is archived."""
    await with_push_integrations(world)
    task = await a_slack_task(world)
    await _archive(world, task)

    assert await _archive(world, task) == []
