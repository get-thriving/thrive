"""Tests for the command that shows the habits."""

from pathlib import Path

from jupiter.cli.command.habit_show import HabitShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.habits.sub.habit.use_case.archive import (
    HabitArchiveArgs,
    HabitArchiveUseCase,
)
from jupiter.core.apps.habits.sub.habit.use_case.suspend import (
    HabitSuspendArgs,
    HabitSuspendUseCase,
)
from jupiter.core.apps.habits.testing.builders import a_habit
from jupiter.core.apps.life_plan.testing.builders import an_aspect
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.testing.world import World


async def test_shows_each_habit_with_how_it_recurs(
    world: World, tmp_path: Path
) -> None:
    """A habit says its period, its Eisenhower box and its difficulty."""
    await a_habit(
        world, "Read a book", eisen=Eisen.IMPORTANT, difficulty=Difficulty.HARD
    )

    shown = await run_command(world, tmp_path, HabitShow)

    assert "#1 Read a book" in shown
    assert "Weekly Important Hard" in shown


async def test_shows_the_aspect_of_a_habit_with_the_life_plan(
    world: World, tmp_path: Path
) -> None:
    """With --include-life-plan a habit names the aspect it is for."""
    health = await an_aspect(world, "Health")
    await a_habit(world, "Meditate", aspect_ref_id=health.ref_id)

    shown = await run_command(world, tmp_path, HabitShow, "--include-life-plan")

    assert "In Aspect Health" in shown


async def test_shows_the_tasks_of_each_habit_when_asked(
    world: World, tmp_path: Path
) -> None:
    """The task made for this week comes under its habit."""
    await a_habit(world, "Read a book")

    without = await run_command(world, tmp_path, HabitShow)
    with_tasks = await run_command(world, tmp_path, HabitShow, "--include-inbox-tasks")

    assert "2026:W25" not in without
    assert "#1 Read a book 2026:W25 Due at 2026-06-21" in with_tasks


async def test_marks_a_suspended_habit(world: World, tmp_path: Path) -> None:
    """A habit that makes no tasks for now says so."""
    habit = await a_habit(world, "Read a book")
    await world.execute(HabitSuspendUseCase, HabitSuspendArgs(ref_id=habit.ref_id))

    shown = await run_command(world, tmp_path, HabitShow)

    assert "#suspended" in shown


async def test_shows_archived_habits_only_when_asked(
    world: World, tmp_path: Path
) -> None:
    """An archived habit is left out, unless --allow-archived asks for it."""
    habit = await a_habit(world, "Read a book")
    await world.execute(HabitArchiveUseCase, HabitArchiveArgs(ref_id=habit.ref_id))

    assert "Read a book" not in await run_command(world, tmp_path, HabitShow)
    assert "Read a book" in await run_command(
        world, tmp_path, HabitShow, "--allow-archived"
    )


async def test_marks_a_key_habit(world: World, tmp_path: Path) -> None:
    """With a key before its name."""
    await a_habit(world, "Read a book", is_key=True)

    assert "#1 🔑 Read a book" in await run_command(world, tmp_path, HabitShow)
