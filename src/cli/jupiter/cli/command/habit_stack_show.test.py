"""Tests for the command that shows the habit stacks."""

from pathlib import Path

from jupiter.cli.command.habit_stack_show import HabitStackShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.habits.testing.builders import a_habit, a_habit_stack
from jupiter.core.testing.world import World


async def test_shows_each_stack_with_its_period(world: World, tmp_path: Path) -> None:
    """A stack says how often it recurs."""
    await a_habit_stack(world, "Morning routine")

    shown = await run_command(world, tmp_path, HabitStackShow)

    assert shown.splitlines()[:2] == [
        "📚 Habit Stacks",
        "┗━━ #1 Morning routine Weekly",
    ]


async def test_shows_the_habits_of_a_stack_when_asked(
    world: World, tmp_path: Path
) -> None:
    """With --include-habits the habits of a stack come under it."""
    habit = await a_habit(world, "Stretch")
    await a_habit_stack(world, "Morning routine", habit)

    without = await run_command(world, tmp_path, HabitStackShow)
    with_habits = await run_command(world, tmp_path, HabitStackShow, "--include-habits")

    assert "Stretch" not in without
    assert "    ┗━━ #1 Stretch" in with_habits
