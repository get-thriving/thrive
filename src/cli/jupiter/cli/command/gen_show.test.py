"""Tests for the command that shows the past runs of task generation."""

from pathlib import Path

from jupiter.cli.command.gen_show import GenShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.chores.testing.builders import a_chore
from jupiter.core.gen.use_case.do import GenDoArgs, GenDoUseCase
from jupiter.core.testing.world import World


async def test_shows_nothing_but_the_header_before_any_run(
    world: World, tmp_path: Path
) -> None:
    """With no runs there is only the header."""
    assert (await run_command(world, tmp_path, GenShow)).strip() == "🗑  Task Generation"


async def test_shows_each_run_with_what_it_was_asked_and_made(
    world: World, tmp_path: Path
) -> None:
    """A new chore makes its task in a run of its own, filtered to that chore."""
    await a_chore(world, "Water the plants")

    shown = await run_command(world, tmp_path, GenShow)

    assert "on 2026-06-15 with 1 entities created, 0 entities updated" in shown
    assert "Generate for 2026-06-15" in shown
    assert "Gen targets: chores" in shown
    assert "Period: Weekly" in shown
    assert "Filter chore ref ids: #1" in shown
    assert "Filter habit ref ids: All" in shown
    assert "Other #1 Water the plants 2026:W25" in shown


async def test_a_run_for_every_period_says_so(world: World, tmp_path: Path) -> None:
    """Asked for no period in particular, it is for all of them."""
    await world.execute(
        GenDoUseCase,
        GenDoArgs(
            gen_even_if_not_modified=False,
            today=None,
            gen_targets=None,
            period=None,
            filter_aspect_ref_ids=None,
            filter_habit_ref_ids=None,
            filter_chore_ref_ids=None,
            filter_metric_ref_ids=None,
            filter_person_ref_ids=None,
            filter_slack_task_ref_ids=None,
            filter_email_task_ref_ids=None,
        ),
    )

    shown = await run_command(world, tmp_path, GenShow)

    assert "Period: All" in shown
    assert "Filter email task ref ids: All" in shown
