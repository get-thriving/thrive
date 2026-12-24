"""Tests for the command that shows the vacations."""

from pathlib import Path

from jupiter.cli.command.vacation_show import VacationShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.vacations.sub.vacation.use_case.archive import (
    VacationArchiveArgs,
    VacationArchiveUseCase,
)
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


async def test_shows_an_archived_vacation_when_asked(
    world: World, tmp_path: Path
) -> None:
    """With --allow-archived an archived vacation is listed too."""
    created = await a_vacation(world, "Beach", "2026-08-01", "2026-08-10")
    await world.execute(
        VacationArchiveUseCase, VacationArchiveArgs(ref_id=created.new_vacation.ref_id)
    )

    assert "Beach" not in await run_command(world, tmp_path, VacationShow)
    assert "Beach" in await run_command(
        world, tmp_path, VacationShow, "--allow-archived"
    )
