"""Tests for the command that shows the past runs of the garbage collector."""

from pathlib import Path

from jupiter.cli.command.gc_show import GCShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.big_plans.testing.builders import a_big_plan, put_in_status
from jupiter.core.gc.use_case.do import GCDoArgs, GCDoUseCase
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.world import World


async def test_shows_nothing_but_the_header_before_any_run(
    world: World, tmp_path: Path
) -> None:
    """With no runs there is only the header."""
    assert (await run_command(world, tmp_path, GCShow)).strip() == "🗑  GC"


async def test_shows_each_run_with_what_it_archived(
    world: World, tmp_path: Path
) -> None:
    """A run says where it came from, its targets and the entities it archived."""
    await put_in_status(
        world, await a_big_plan(world, "Move house"), BigPlanStatus.DONE
    )
    await world.execute(GCDoUseCase, GCDoArgs(gc_targets=[SyncTarget.BIG_PLANS]))

    shown = await run_command(world, tmp_path, GCShow)

    assert "on 2026-06-15 with 1 entities archived" in shown
    assert "GC targets: big-plans" in shown
    assert "BigPlan #1 Move house" in shown
