"""Tests for the command that shows the smart lists."""

from pathlib import Path

from jupiter.cli.command.smart_list_show import SmartListShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
)
from jupiter.core.testing.world import World


async def test_shows_the_lists_and_their_items_when_asked(
    world: World, tmp_path: Path
) -> None:
    """With --include-items the items of a list, done or not, come under it."""
    books = await a_smart_list(world, "Books")
    await a_smart_list_item(world, books.ref_id, "Dune")

    without = await run_command(world, tmp_path, SmartListShow)
    with_items = await run_command(world, tmp_path, SmartListShow, "--include-items")

    assert without.splitlines()[:2] == ["🏛️  Smart Lists", "┗━━ #1 Books"]
    assert "Dune" not in without
    assert with_items.splitlines()[:3] == [
        "🏛️  Smart Lists",
        "┗━━ #1 Books",
        "    ┗━━ #1 Dune 🔲",
    ]
