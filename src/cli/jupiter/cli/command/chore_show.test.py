"""Tests for the command that shows the chores."""

from pathlib import Path

from jupiter.cli.command.chore_show import ChoreShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.chores.testing.builders import a_chore
from jupiter.core.apps.chores.use_case.archive import (
    ChoreArchiveArgs,
    ChoreArchiveUseCase,
)
from jupiter.core.apps.chores.use_case.suspend import (
    ChoreSuspendArgs,
    ChoreSuspendUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import an_aspect
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate


async def test_shows_each_chore_with_how_it_recurs(
    world: World, tmp_path: Path
) -> None:
    """A chore says its period, its Eisenhower box and its difficulty."""
    await a_chore(
        world, "Water the plants", eisen=Eisen.IMPORTANT, difficulty=Difficulty.HARD
    )

    shown = await run_command(world, tmp_path, ChoreShow)

    assert "#1 Water the plants" in shown
    assert "Weekly Important Hard" in shown


async def test_shows_the_aspect_of_a_chore_with_the_life_plan(
    world: World, tmp_path: Path
) -> None:
    """With --include-life-plan a chore names the aspect it is for."""
    health = await an_aspect(world, "Health")
    await a_chore(world, "Stretch", aspect_ref_id=health.ref_id)

    shown = await run_command(world, tmp_path, ChoreShow, "--include-life-plan")

    assert "In Aspect Health" in shown


async def test_shows_the_tasks_of_each_chore_when_asked(
    world: World, tmp_path: Path
) -> None:
    """The task made for this week comes under its chore."""
    await a_chore(world, "Water the plants")

    without = await run_command(world, tmp_path, ChoreShow)
    with_tasks = await run_command(world, tmp_path, ChoreShow, "--include-inbox-tasks")

    assert "2026:W25" not in without
    assert "#1 Water the plants 2026:W25 Due at 2026-06-21" in with_tasks


async def test_marks_a_suspended_chore(world: World, tmp_path: Path) -> None:
    """A chore that makes no tasks for now says so."""
    chore = await a_chore(world, "Water the plants")
    await world.execute(ChoreSuspendUseCase, ChoreSuspendArgs(ref_id=chore.ref_id))

    shown = await run_command(world, tmp_path, ChoreShow)

    assert "#suspended" in shown


async def test_shows_archived_chores_only_when_asked(
    world: World, tmp_path: Path
) -> None:
    """An archived chore is left out, unless --allow-archived asks for it."""
    chore = await a_chore(world, "Water the plants")
    await world.execute(ChoreArchiveUseCase, ChoreArchiveArgs(ref_id=chore.ref_id))

    assert "Water the plants" not in await run_command(world, tmp_path, ChoreShow)
    assert "Water the plants" in await run_command(
        world, tmp_path, ChoreShow, "--allow-archived"
    )


async def test_shows_a_key_chore_and_when_it_runs(world: World, tmp_path: Path) -> None:
    """A key chore is marked, and says the days it starts and ends at."""
    await a_chore(
        world,
        "Water the plants",
        is_key=True,
        start_at_date=ADate.from_str("2026-06-01"),
        end_at_date=ADate.from_str("2026-12-31"),
    )

    shown = await run_command(world, tmp_path, ChoreShow)

    assert "#1 🔑 Water the plants" in shown
    assert "Start at 2026-06-01" in shown
    assert "End at 2026-12-31" in shown
