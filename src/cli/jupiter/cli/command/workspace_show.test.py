"""Tests for the command that shows the workspace.

The command runs its use case against a `World`, with the session a `login`
would have stored, and prints to a console that records what it was given.
"""

from argparse import Namespace
from pathlib import Path

import pytest
from jupiter.cli.command.workspace_show import WorkspaceShow
from jupiter.cli.config import JupiterCliProperties
from jupiter.core.testing.world import World, realm_codec_registry
from jupiter.core.workspaces.use_case.load import WorkspaceLoadUseCase
from jupiter.framework.appform.cli.session_storage import (
    SessionInfo,
    SessionInfoNotFoundError,
    SessionStorage,
)
from rich.console import Console


def _command(world: World, session_path: Path) -> WorkspaceShow:
    return WorkspaceShow(
        world.global_properties,
        JupiterCliProperties(
            docs_url="https://docs.example.com",
            docs_init_workspace_url="https://docs.example.com/init",
            session_info_path=session_path,
            sqlite_db_url="sqlite+aiosqlite:///unused.sqlite",
            alembic_ini_path=Path("unused.ini"),
            alembic_migrations_path=Path("unused"),
            auth_token_secret="unused",  # nosec B106 - the command signs nothing
        ),
        realm_codec_registry(),
        SessionStorage(session_path, realm_codec_registry()),
        world.use_case(WorkspaceLoadUseCase),
    )


def _console() -> Console:
    return Console(record=True, width=100, color_system=None)


async def test_shows_the_workspace_and_its_features(
    world: World, tmp_path: Path
) -> None:
    """The workspace's name heads a tree of its feature flags."""
    session_path = tmp_path / "session.json"
    SessionStorage(session_path, realm_codec_registry()).store(
        SessionInfo(auth_token_ext=world.auth_token_ext())
    )
    console = _console()

    await _command(world, session_path).run(console, Namespace())

    shown = console.export_text()
    assert shown.startswith("⭐ Work")
    assert "Feature Flags:" in shown
    assert "✅ chores" in shown


async def test_refuses_to_run_when_no_one_is_logged_in(
    world: World, tmp_path: Path
) -> None:
    """With no session stored, the user is told to log in first."""
    with pytest.raises(SessionInfoNotFoundError):
        await _command(world, tmp_path / "session.json").run(_console(), Namespace())


def test_is_named_after_its_use_case(world: World, tmp_path: Path) -> None:
    """The command line calls it what the use case is called."""
    assert _command(world, tmp_path / "session.json").name() == "workspace-load"
