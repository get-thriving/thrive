"""Tests for the command that resets a forgotten password."""

from pathlib import Path

from jupiter.cli.command.login import Login
from jupiter.cli.command.reset_password import ResetPassword
from jupiter.cli.testing.commands import a_command, run
from jupiter.core.auth.testing.builders import new_recovery_token
from jupiter.core.testing.world import World

_NEW_PASSWORD = "a-New-password-2"  # nosec B105 - a test user's


async def test_gives_a_new_recovery_token_and_the_new_password_works(
    world: World, tmp_path: Path
) -> None:
    """The recovery token is used up: the user is shown the one to keep now."""
    token = await new_recovery_token(world)
    session_path = tmp_path / "session.json"

    shown = await run(
        a_command(world, ResetPassword, session_path),
        "--email-address",
        "ada@example.com",
        "--recovery-token",
        token.token,
        "--new-password",
        _NEW_PASSWORD,
        "--new-password-repeat",
        _NEW_PASSWORD,
    )

    assert shown.startswith("Your recovery token is ")
    new_token = shown.splitlines()[0].removeprefix("Your recovery token is ")
    assert new_token
    assert new_token != token.token
    assert shown.splitlines()[1] == "Store it in a safe place!"
    await run(
        a_command(world, Login, session_path),
        "--email-address",
        "ada@example.com",
        "--password",
        _NEW_PASSWORD,
    )


def test_streams_no_progress(world: World, tmp_path: Path) -> None:
    """Unlike other guest commands: it prints the new recovery token at its end, which a progress stream would bury."""
    command = a_command(world, ResetPassword, tmp_path / "session.json")

    assert command.should_have_streaming_progress_report is False
