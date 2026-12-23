"""Tests for the command that shows a time plan."""

from pathlib import Path

from jupiter.cli.command.time_plan_load import TimePlanLoad
from jupiter.cli.testing.commands import a_command, logged_in
from jupiter.core.testing.world import World


def test_is_not_offered_on_the_command_line(world: World, tmp_path: Path) -> None:
    """Time plans are for the web app and the API, so the CLI leaves it out."""
    command = a_command(world, TimePlanLoad, logged_in(world, tmp_path))

    assert command.is_allowed_for_component is False
