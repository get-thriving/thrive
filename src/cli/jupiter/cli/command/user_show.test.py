"""Tests for the command that shows the user."""

from pathlib import Path

from jupiter.cli.command.user_show import UserShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.testing.world import World


async def test_shows_the_user_and_their_feature_flags(
    world: World, tmp_path: Path
) -> None:
    """The user's name heads their email address, timezone and feature flags."""
    shown = await run_command(world, tmp_path, UserShow)

    assert shown.splitlines()[:4] == [
        "⭐ Ada",
        "┣━━ Ada ada@example.com Europe/London",
        "┗━━ Feature Flags:",
        "    └── ☑️ gamification",
    ]
