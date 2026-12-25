"""Tests for the command that shows the Slack tasks."""

from pathlib import Path

import pytest
from jupiter.cli.command.slack_task_show import SlackTaskShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.push_integrations.sub.slack.use_case.archive import (
    SlackTaskArchiveArgs,
    SlackTaskArchiveUseCase,
)
from jupiter.core.push_integrations.sub.slack.use_case.update import (
    SlackTaskUpdateUseCase,
)
from jupiter.core.push_integrations.testing.builders import (
    a_slack_task,
    slack_task_update_args,
    with_push_integrations,
)
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_shows_each_slack_task_with_its_inbox_task_when_asked(
    world: World, tmp_path: Path
) -> None:
    """A Slack task says who said what where, and with --include-inbox-tasks
    the task it made."""
    await with_push_integrations(world)
    await a_slack_task(world, "Can you review the plan?")

    shown = await run_command(world, tmp_path, SlackTaskShow, "--include-inbox-tasks")

    assert shown.splitlines()[1] == (
        "┗━━ #1 @test-user in #general said 💬 Can you review the plan?"
    )
    assert "Respond to test-user on general" in shown


async def test_is_refused_while_slack_tasks_are_off(
    world: World, tmp_path: Path
) -> None:
    """Slack tasks are off for every workspace until they are turned on."""
    with pytest.raises(UnavailableForContextError):
        await run_command(world, tmp_path, SlackTaskShow)


async def test_a_direct_message_and_an_archived_task(
    world: World, tmp_path: Path
) -> None:
    """A message with no channel was sent as a DM, and with --allow-archived an
    archived task comes too, without its inbox task."""
    await with_push_integrations(world)
    direct = await a_slack_task(world, "Can you review the plan?")
    await world.execute(
        SlackTaskUpdateUseCase, slack_task_update_args(direct, channel=None)
    )
    archived = await a_slack_task(world, "Lunch?", generated=False)
    await world.execute(SlackTaskArchiveUseCase, SlackTaskArchiveArgs(archived.ref_id))

    shown = await run_command(
        world, tmp_path, SlackTaskShow, "--include-inbox-tasks", "--allow-archived"
    )

    lines = [line.rstrip() for line in shown.splitlines()]
    assert lines[1] == "┣━━ #1 @test-user as DM said 💬 Can you review the plan?"
    assert lines[-2:] == [
        "┗━━ #2 @test-user in #general said 💬 Lunch?",
        "    ┗━━ Regular Easy",
    ]
