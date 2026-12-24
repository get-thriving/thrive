"""Tests for the command that logs out."""

from argparse import Namespace
from pathlib import Path

from jupiter.cli.command.logout import Logout
from jupiter.cli.testing.commands import logged_in
from jupiter.core.testing.world import World, realm_codec_registry
from jupiter.framework.appform.cli.session_storage import SessionStorage
from rich.console import Console


async def test_forgets_the_session(world: World, tmp_path: Path) -> None:
    """The next command has no one logged in."""
    storage = SessionStorage(logged_in(world, tmp_path), realm_codec_registry())

    await Logout(storage).run(Console(), Namespace())

    assert storage.load_optional() is None


def test_is_called_logout_and_reports_no_progress(tmp_path: Path) -> None:
    """It runs no use case, so there is no progress to stream."""
    command = Logout(SessionStorage(tmp_path / "session.json", realm_codec_registry()))

    assert command.name() == "logout"
    assert command.description() == "Logout of the application"
    assert command.should_have_streaming_progress_report is False
