"""Tests for the command that shows the vacations."""

from pathlib import Path

from jupiter.cli.command.vacation_show import VacationShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.vacations.testing.builders import a_vacation
from jupiter.core.testing.world import World


async def test_shows_the_vacations_by_when_they_start(
    world: World, tmp_path: Path
) -> None:
    """Each vacation says when it starts and ends, the soonest first."""
    await a_vacation(world, "Beach", "2026-08-01", "2026-08-10")
    await a_vacation(world, "Mountains", "2026-07-01", "2026-07-05")

    shown = await run_command(world, tmp_path, VacationShow)

    assert shown.splitlines()[:3] == [
        "🌴 Vacations",
        "┣━━ #2 Mountains Start at 2026-07-01 End at 2026-07-05",
        "┗━━ #1 Beach Start at 2026-08-01 End at 2026-08-10",
    ]
