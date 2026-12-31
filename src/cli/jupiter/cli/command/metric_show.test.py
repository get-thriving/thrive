"""Tests for the command that shows the metrics."""

from pathlib import Path

from jupiter.cli.command.metric_show import MetricShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.metrics.sub.entry.use_case.archive import (
    MetricEntryArchiveArgs,
    MetricEntryArchiveUseCase,
)
from jupiter.core.apps.metrics.testing.builders import (
    a_metric,
    an_entry,
    metric_entry_link,
)
from jupiter.core.apps.metrics.unit import MetricUnit
from jupiter.core.apps.metrics.use_case.archive import (
    MetricArchiveArgs,
    MetricArchiveUseCase,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.entity_icon import EntityIcon
from jupiter.core.common.recurring_task_due_at_day import RecurringTaskDueAtDay
from jupiter.core.common.recurring_task_due_at_month import RecurringTaskDueAtMonth
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.notes.testing.builders import create_note, paragraph
from jupiter.core.testing.world import World


async def test_shows_each_metric_alone_without_its_entries(
    world: World, tmp_path: Path
) -> None:
    """A metric with nothing to collect is a line of its own."""
    metric = await a_metric(world, "Weight")
    await an_entry(world, metric.ref_id, 70.5)

    shown = await run_command(world, tmp_path, MetricShow)

    assert shown.splitlines()[:2] == ["📈 Metrics", "┗━━ #1 Weight"]
    assert "70.5" not in shown


async def test_shows_the_entries_and_which_way_they_went_when_asked(
    world: World, tmp_path: Path
) -> None:
    """With --include-entries each entry says whether it went up or down."""
    metric = await a_metric(world, "Weight")
    await an_entry(world, metric.ref_id, 70.5, "2026-06-10")
    await an_entry(world, metric.ref_id, 71.0, "2026-06-12")
    await an_entry(world, metric.ref_id, 69.5, "2026-06-14")

    shown = await run_command(world, tmp_path, MetricShow, "--include-entries")

    assert [line.rstrip() for line in shown.splitlines()[1:5]] == [
        "┗━━ #1 Weight",
        "    ┣━━ #1 2026-06-10 value=70.5",
        "    ┣━━ #2 2026-06-12 value=71.0 ⬆️",
        "    ┗━━ #3 2026-06-14 value=69.5 ⬇️",
    ]


async def test_shows_how_a_metric_is_collected(world: World, tmp_path: Path) -> None:
    """Its icon and unit, and the period, kind and days of its collection task."""
    yearly = RecurringTaskPeriod.YEARLY
    await a_metric(
        world,
        "Weight",
        icon=EntityIcon("🏋"),
        metric_unit=MetricUnit.WEIGHT,
        collection_period=yearly,
        collection_eisen=Eisen.IMPORTANT,
        collection_difficulty=Difficulty.HARD,
        collection_actionable_from_day=RecurringTaskDueAtDay.build(yearly, 3),
        collection_actionable_from_month=RecurringTaskDueAtMonth.build(yearly, 2),
        collection_due_at_day=RecurringTaskDueAtDay.build(yearly, 10),
        collection_due_at_month=RecurringTaskDueAtMonth.build(yearly, 4),
    )

    shown = await run_command(
        world, tmp_path, MetricShow, "--include-collection-inbox-tasks"
    )

    lines = [line.rstrip() for line in shown.splitlines()]
    assert lines[1] == "┗━━ #1 🏋 Weight (Weight)"
    assert "Yearly" in lines[2]
    for said in ("Important", "Hard", "Due at day 10", "Due at month 4"):
        assert said in lines[2], said
    assert "📥 Collection Tasks:" in shown


async def test_shows_the_notes_of_entries_and_greys_out_what_is_archived(
    world: World, tmp_path: Path
) -> None:
    """An entry that holds its value is neither up nor down."""
    metric = await a_metric(world, "Weight")
    first = await an_entry(world, metric.ref_id, 70.5, "2026-06-10")
    second = await an_entry(world, metric.ref_id, 70.5, "2026-06-12")
    await create_note(world, metric_entry_link(first), [paragraph("After a run")])
    await world.execute(
        MetricEntryArchiveUseCase, MetricEntryArchiveArgs(ref_id=second.ref_id)
    )
    archived = await a_metric(world, "Sleep")
    await world.execute(MetricArchiveUseCase, MetricArchiveArgs(ref_id=archived.ref_id))

    shown = await run_command(
        world,
        tmp_path,
        MetricShow,
        "--include-entries",
        "--include-metric-entry-notes",
        "--allow-archived",
    )

    lines = [line.rstrip() for line in shown.splitlines()]
    assert lines[1:5] == [
        "┣━━ #1 Weight",
        "┃   ┣━━ #1 2026-06-10 value=70.5 notes=After a run",
        "┃   ┗━━ #2 2026-06-12 value=70.5",
        "┗━━ #2 Sleep",
    ]
