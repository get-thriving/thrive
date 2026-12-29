"""Tests for the command that shows the user."""

from pathlib import Path

from jupiter.cli.command.user_show import UserShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.features import UserFeature
from jupiter.core.testing.world import World
from jupiter.core.users.use_case.change_feature_flags import (
    UserChangeFeatureFlagsArgs,
    UserChangeFeatureFlagsUseCase,
)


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


async def test_shows_the_scores_of_a_user_who_plays(
    world: World, tmp_path: Path
) -> None:
    """With gamification on, its flag is ticked and the scores and streaks come after it."""
    await world.execute(
        UserChangeFeatureFlagsUseCase,
        UserChangeFeatureFlagsArgs(feature_flags={UserFeature.GAMIFICATION}),
    )

    shown = await run_command(world, tmp_path, UserShow)

    assert [line.rstrip() for line in shown.splitlines()[2:6]] == [
        "┣━━ Feature Flags:",
        "┃   └── ✅ gamification",
        "┣━━ 🎮 Gamification:",
        "┃   └── 💪 Scores:",
    ]
    assert [line.rstrip() for line in shown.splitlines()[-3:]] == [
        "┗━━ 🔥 Streaks:",
        "    ├── Any task: current 0, best 0",
        "    └── Any habit: current 0, best 0",
    ]
