"""Tests for the command that shows the aspects of the life plan."""

from pathlib import Path

from jupiter.cli.command.aspect_show import AspectShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.life_plan.testing.builders import an_aspect
from jupiter.core.testing.world import World


async def test_shows_the_root_aspect_alone_at_first(
    world: World, tmp_path: Path
) -> None:
    """A new workspace has the one root aspect every other hangs off."""
    shown = await run_command(world, tmp_path, AspectShow)

    assert shown.splitlines()[:2] == ["💡 Aspects", "┗━━ #1 Life"]


async def test_shows_the_aspects_nested_under_their_parents(
    world: World, tmp_path: Path
) -> None:
    """Each aspect sits under its parent, in the order they were made."""
    health = await an_aspect(world, "Health")
    await an_aspect(world, "Sleep", parent=health)
    await an_aspect(world, "Work")

    shown = await run_command(world, tmp_path, AspectShow)

    assert shown.splitlines()[:5] == [
        "💡 Aspects",
        "┗━━ #1 Life",
        "    ┣━━ #2 Health",
        "    ┃   ┗━━ #3 Sleep",
        "    ┗━━ #4 Work",
    ]
