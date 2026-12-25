"""Tests for the command that shows the schedule streams."""

from pathlib import Path

from jupiter.cli.command.schedule_stream_show import ScheduleStreamShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.schedule.testing.builders import a_stream
from jupiter.core.testing.world import World


async def test_shows_the_streams_of_the_workspace(world: World, tmp_path: Path) -> None:
    """The stream every workspace starts with is there, and any made since."""
    await a_stream(world, "Family")

    shown = await run_command(world, tmp_path, ScheduleStreamShow)

    assert "📅 Schedule Streams" in shown
    assert "#1 Work" in shown
    assert "#2 Family" in shown
