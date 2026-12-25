"""Tests for the command that shows the workspace."""

from pathlib import Path

import pytest
from jupiter.cli.command.workspace_show import WorkspaceShow
from jupiter.cli.testing.commands import a_command, run, run_command
from jupiter.core.testing.world import World
from jupiter.framework.appform.cli.session_storage import SessionInfoNotFoundError


async def test_shows_the_workspace_and_its_features(
    world: World, tmp_path: Path
) -> None:
    """The workspace's name heads a tree of its feature flags."""
    shown = await run_command(world, tmp_path, WorkspaceShow)

    assert shown.startswith("⭐ Work")
    assert "Feature Flags:" in shown
    assert "✅ chores" in shown


async def test_refuses_to_run_when_no_one_is_logged_in(
    world: World, tmp_path: Path
) -> None:
    """With no session stored, the user is told to log in first."""
    with pytest.raises(SessionInfoNotFoundError):
        await run(a_command(world, WorkspaceShow, tmp_path / "session.json"))


def test_is_named_after_its_use_case(world: World, tmp_path: Path) -> None:
    """The command line calls it what the use case is called."""
    command = a_command(world, WorkspaceShow, tmp_path / "session.json")

    assert command.name() == "workspace-load"
