"""Tests for the command that logs in."""

from pathlib import Path

import pytest
from jupiter.cli.command.login import Login
from jupiter.cli.testing.commands import a_command, run
from jupiter.core.application.use_case.login_local import InvalidLoginCredentialsError
from jupiter.core.testing.world import DEFAULT_PASSWORD, World, realm_codec_registry
from jupiter.framework.appform.cli.session_storage import SessionStorage


async def test_keeps_the_session_of_the_user_who_logged_in(
    world: World, tmp_path: Path
) -> None:
    """The commands that follow run as the user, and nothing is printed."""
    session_path = tmp_path / "session.json"

    shown = await run(
        a_command(world, Login, session_path),
        "--email-address",
        "ada@example.com",
        "--password",
        DEFAULT_PASSWORD,
    )

    assert shown.strip() == ""
    stored = SessionStorage(session_path, realm_codec_registry()).load_optional()
    assert stored is not None


async def test_keeps_no_session_for_a_wrong_password(
    world: World, tmp_path: Path
) -> None:
    """The wrong password is refused, and no one is logged in."""
    session_path = tmp_path / "session.json"

    with pytest.raises(InvalidLoginCredentialsError):
        await run(
            a_command(world, Login, session_path),
            "--email-address",
            "ada@example.com",
            "--password",
            "not-the-Password-1",
        )

    assert SessionStorage(session_path, realm_codec_registry()).load_optional() is None
