"""Tests for the command that shows the email tasks."""

from pathlib import Path

import pytest
from jupiter.cli.command.email_task_show import EmailTaskShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.push_integrations.sub.email.use_case.archive import (
    EmailTaskArchiveArgs,
    EmailTaskArchiveUseCase,
)
from jupiter.core.push_integrations.testing.builders import (
    an_email_task,
    with_push_integrations,
)
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_shows_each_email_task_with_its_inbox_task_when_asked(
    world: World, tmp_path: Path
) -> None:
    """An email task says who wrote to whom about what, and with
    --include-inbox-task the task it made."""
    await with_push_integrations(world)
    await an_email_task(world, "Lunch on Friday?")

    shown = await run_command(world, tmp_path, EmailTaskShow, "--include-inbox-task")

    assert shown.splitlines()[1] == (
        "┗━━ #1 Sender <sender@example.com> to recipient@example.com  on 💬 Lunch on Friday?"
    )
    assert (
        "Respond to Sender's <sender@example.com> message sent to recipient@example.com"
        in shown
    )
    assert "generation aspect" not in shown


async def test_is_refused_while_email_tasks_are_off(
    world: World, tmp_path: Path
) -> None:
    """Email tasks are off for every workspace until they are turned on."""
    with pytest.raises(UnavailableForContextError):
        await run_command(world, tmp_path, EmailTaskShow)


async def test_an_archived_email_task_comes_when_asked(
    world: World, tmp_path: Path
) -> None:
    """With --allow-archived, and with no inbox task when none was made."""
    await with_push_integrations(world)
    archived = await an_email_task(world, "Lunch on Friday?", generated=False)
    await world.execute(EmailTaskArchiveUseCase, EmailTaskArchiveArgs(archived.ref_id))

    assert "Lunch on Friday?" not in await run_command(world, tmp_path, EmailTaskShow)
    shown = await run_command(
        world, tmp_path, EmailTaskShow, "--include-inbox-task", "--allow-archived"
    )

    assert [line.rstrip() for line in shown.splitlines()[2:]] == [
        "    ┗━━ Regular Easy"
    ]
