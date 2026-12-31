"""Tests for the command that shows the chore stacks."""

from pathlib import Path

from jupiter.cli.command.chore_stack_show import ChoreStackShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.chores.sub.stack.use_case.archive import (
    ChoreStackArchiveArgs,
    ChoreStackArchiveUseCase,
)
from jupiter.core.apps.chores.testing.builders import a_chore, a_chore_stack
from jupiter.core.testing.world import World


async def test_shows_each_stack_with_its_period(world: World, tmp_path: Path) -> None:
    """A stack says how often it recurs."""
    await a_chore_stack(world, "Saturday cleaning")

    shown = await run_command(world, tmp_path, ChoreStackShow)

    assert shown.splitlines()[:2] == [
        "📚 Chore Stacks",
        "┗━━ #1 Saturday cleaning Weekly",
    ]


async def test_shows_the_chores_of_a_stack_when_asked(
    world: World, tmp_path: Path
) -> None:
    """With --include-chores the chores of a stack come under it."""
    chore = await a_chore(world, "Vacuum")
    await a_chore_stack(world, "Saturday cleaning", chore)

    without = await run_command(world, tmp_path, ChoreStackShow)
    with_chores = await run_command(world, tmp_path, ChoreStackShow, "--include-chores")

    assert "Vacuum" not in without
    assert "    ┗━━ #1 Vacuum" in with_chores


async def test_shows_an_archived_stack_when_asked(world: World, tmp_path: Path) -> None:
    """With --allow-archived an archived stack is listed too."""
    stack = await a_chore_stack(world, "Saturday cleaning")
    await world.execute(
        ChoreStackArchiveUseCase, ChoreStackArchiveArgs(ref_id=stack.ref_id)
    )

    assert "Saturday cleaning" not in await run_command(world, tmp_path, ChoreStackShow)
    assert "Saturday cleaning" in await run_command(
        world, tmp_path, ChoreStackShow, "--allow-archived"
    )
