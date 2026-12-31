"""Tests for the command that searches across everything."""

from pathlib import Path

from jupiter.cli.command.search import Search
from jupiter.cli.testing.commands import run_command
from jupiter.core.common.sub.search.testing.builders import (
    a_chore_named,
    a_note_on,
    archived,
    index,
)
from jupiter.core.testing.world import World


async def test_lists_each_match_with_its_kind_id_and_when_it_changed(
    world: World, tmp_path: Path
) -> None:
    """The match's name, with what was found in it, and how long ago it changed."""
    await index(world, await a_chore_named(world, "Return the books"))
    await index(world, await a_chore_named(world, "Water the plants"))

    shown = await run_command(
        world, tmp_path, Search, "--query", "books", "--limit", "10"
    )

    lines = shown.splitlines()
    assert lines[0] == "🚀 Showing 1 matches on this page of 1 total:"
    assert len(lines) == 2
    assert "Chore" in lines[1]
    assert "#1 Return the books [Modified " in lines[1]


async def test_says_when_a_match_was_archived(world: World, tmp_path: Path) -> None:
    """An archived match shows when it was archived, not when it last changed."""
    await index(world, archived(await a_chore_named(world, "Return the books")))

    shown = await run_command(
        world,
        tmp_path,
        Search,
        "--query",
        "books",
        "--limit",
        "10",
        "--include-archived",
    )

    assert "#1 Return the books [Archived " in shown


async def test_shows_no_match_for_what_is_not_there(
    world: World, tmp_path: Path
) -> None:
    """Only the count is shown."""
    shown = await run_command(
        world, tmp_path, Search, "--query", "books", "--limit", "10"
    )

    assert shown.splitlines() == ["🚀 Showing 0 matches on this page of 0 total:"]


async def test_shows_what_was_found_in_the_note(world: World, tmp_path: Path) -> None:
    """When the note matches too, its snippet follows the name."""
    chore = await a_chore_named(world, "Return the books")
    await index(world, chore, note=a_note_on(chore, "The books are due on Friday"))

    shown = await run_command(
        world, tmp_path, Search, "--query", "books", "--limit", "10"
    )

    assert " — " in shown.splitlines()[1]
    assert "due on Friday" in shown.splitlines()[1]
