"""Tests for the command that shows the metrics."""

from pathlib import Path

from jupiter.cli.command.metric_show import MetricShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.metrics.testing.builders import a_metric, an_entry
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
