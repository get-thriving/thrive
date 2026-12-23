"""Tests for the command that shows the Slack tasks."""

from pathlib import Path

import pytest
from jupiter.cli.command.slack_task_show import SlackTaskShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.push_integrations.testing.builders import (
    a_slack_task,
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
