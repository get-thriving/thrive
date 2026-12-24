"""Tests for the command that reports on what was done in a period."""

from pathlib import Path

from jupiter.cli.command.report import Report
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.big_plans.testing.builders import a_big_plan, put_in_status
from jupiter.core.apps.chores.testing.builders import a_chore
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_todo_task,
    put_task_in_status,
)
from jupiter.core.testing.world import World


def _counts(shown: str, state: str) -> dict[str, str]:
    """A row of the table of inbox tasks, by the column each count is in."""
    (header,) = [line for line in shown.splitlines() if "┃ State" in line]
    (row,) = [line for line in shown.splitlines() if f"│ {state}" in line]
    columns = [cell.strip() for cell in header.split("┃")[3:-1]]
    counts = [cell.strip() for cell in row.split("│")[2:-1]]
    return dict(zip(columns, counts, strict=True))


async def test_counts_the_tasks_of_the_week_by_state_and_source(
    world: World, tmp_path: Path
) -> None:
    """Each state of the inbox tasks, in total and for each kind of source."""
    await put_task_in_status(
        world, await a_todo_task(world, "Buy milk"), InboxTaskStatus.DONE
    )
    await a_todo_task(world, "Call the bank")
    await a_chore(world, "Water the plants")

    shown = await run_command(world, tmp_path, Report, "--period", "weekly")

    assert shown.startswith("🚀 Weekly as of 2026-06-15:")
    created = _counts(shown, "📥 Created")
    assert (created["Total"], created["Todo Task"], created["Chore"]) == ("3", "2", "1")
    assert created["Habit"] == "0"
    not_started = _counts(shown, "🔧 Not Started")
    assert (not_started["Total"], not_started["Todo Task"]) == ("2", "1")
    done = _counts(shown, "✅ Done")
    assert (done["Total"], done["Todo Task"], done["Chore"]) == ("1", "1", "0")


async def test_names_the_big_plans_done(world: World, tmp_path: Path) -> None:
    """The big plans are counted by state, and those done named."""
    await put_in_status(
        world, await a_big_plan(world, "Move house"), BigPlanStatus.DONE
    )
    await a_big_plan(world, "Learn Dutch")

    shown = await run_command(world, tmp_path, Report, "--period", "weekly")

    assert "🧭 Created: 2" in shown
    assert "🔧 Not Started: 1" in shown
    assert "✅ Done: 1" in shown
    assert shown.split("✅ Done: 1")[1].splitlines()[1].strip() == "└── #1 Move house"


async def test_breaks_the_week_down_into_its_days_when_asked(
    world: World, tmp_path: Path
) -> None:
    """--breakdowns periods with --breakdown-period daily has a part for each day."""
    await a_todo_task(world, "Buy milk")

    shown = await run_command(
        world,
        tmp_path,
        Report,
        "--period",
        "weekly",
        "--breakdowns",
        "periods",
        "--breakdown-period",
        "daily",
    )

    assert "⌛ By Periods:" in shown
    assert "🌍 Global:" not in shown
