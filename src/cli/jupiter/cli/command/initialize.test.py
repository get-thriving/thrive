"""Tests for the command that signs a user up with their workspace."""

from pathlib import Path

from jupiter.cli.command.initialize import Initialize
from jupiter.cli.testing.commands import a_command, run
from jupiter.core.testing.world import DEFAULT_PASSWORD, World, realm_codec_registry
from jupiter.core.users.root import User
from jupiter.framework.appform.cli.session_storage import SessionStorage


async def test_signs_up_logs_in_and_shows_the_recovery_token(
    world: World, tmp_path: Path
) -> None:
    """The new user is logged in, and shown the token to recover their account."""
    session_path = tmp_path / "session.json"

    shown = await run(
        a_command(world, Initialize, session_path),
        "--user-email-address",
        "grace@example.com",
        "--user-name",
        "Grace",
        "--user-timezone",
        "Europe/London",
        "--user-feature-flags",
        "gamification",
        "--auth-password",
        DEFAULT_PASSWORD,
        "--auth-password-repeat",
        DEFAULT_PASSWORD,
        "--user-birthday",
        "9 Dec",
        "--user-birth-year",
        "1906",
        "--workspace-name",
        "Navy",
        "--workspace-first-schedule-stream-name",
        "Work",
        "--workspace-root-aspect-name",
        "Life",
        "--workspace-feature-flags",
        "chores",
    )

    first, second = shown.splitlines()[:2]
    assert first.startswith("Your recovery token is ")
    assert len(first.removeprefix("Your recovery token is ")) > 0
    assert second == "Store it in a safe place!"
    assert SessionStorage(session_path, realm_codec_registry()).load_optional()
    async with world.uow() as uow:
        names = {str(u.name) for u in await uow.get_for(User).find_all()}
    assert "Grace" in names


def test_streams_no_progress(world: World, tmp_path: Path) -> None:
    """Unlike other guest commands: it prints the recovery token at its end, which a progress stream would bury."""
    command = a_command(world, Initialize, tmp_path / "session.json")

    assert command.should_have_streaming_progress_report is False
