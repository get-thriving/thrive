"""Tests for the command that shows the travel wishes."""

from pathlib import Path

from jupiter.cli.command.travel_wish_show import TravelWishShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.vacations.testing.builders import a_travel_wish
from jupiter.core.testing.world import World


async def test_shows_the_travel_wishes_by_name(world: World, tmp_path: Path) -> None:
    """The wishes are listed by the place, in the order of the alphabet."""
    await a_travel_wish(world, "Kyoto")
    await a_travel_wish(world, "Andes")

    shown = await run_command(world, tmp_path, TravelWishShow)

    assert shown.splitlines()[:3] == [
        "✈️ Travel Wishes",
        "┣━━ #2 Andes",
        "┗━━ #1 Kyoto",
    ]
