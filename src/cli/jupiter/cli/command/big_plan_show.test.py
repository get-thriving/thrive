"""Tests for the command that shows the big plans."""

from pathlib import Path

from jupiter.cli.command.big_plan_show import BigPlanShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.big_plans.use_case.archive import (
    BigPlanArchiveArgs,
    BigPlanArchiveUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import an_aspect
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan_task
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate


async def test_shows_nothing_but_the_header_with_no_big_plans(
    world: World, tmp_path: Path
) -> None:
    """With no big plans there is only the header."""
    assert (await run_command(world, tmp_path, BigPlanShow)).strip() == "🌍 Big Plans"


async def test_shows_each_big_plan_with_its_dates_and_aspect(
    world: World, tmp_path: Path
) -> None:
    """A big plan says when it starts and ends, and with --include-life-plan the
    aspect it is for."""
    health = await an_aspect(world, "Health")
    await a_big_plan(
        world,
        "Run a marathon",
        aspect_ref_id=health.ref_id,
        actionable_date=ADate.from_str("2026-07-01"),
        due_date=ADate.from_str("2026-10-01"),
        is_key=True,
    )

    shown = await run_command(world, tmp_path, BigPlanShow, "--include-life-plan")

    assert "#1 🔑 Run a marathon" in shown
    assert "From 2026-07-01 Due at 2026-10-01 In Aspect Health" in shown


async def test_leaves_the_aspect_out_without_the_life_plan(
    world: World, tmp_path: Path
) -> None:
    """With the life plan off there is no aspect to name."""
    await a_big_plan(world, "Move house")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    shown = await run_command(world, tmp_path, BigPlanShow, "--include-life-plan")

    assert "#1 Move house" in shown
    assert "In Aspect" not in shown


async def test_shows_the_inbox_tasks_of_each_big_plan_when_asked(
    world: World, tmp_path: Path
) -> None:
    """The tasks of a big plan come under it with --include-inbox-tasks."""
    big_plan = await a_big_plan(world, "Move house")
    await a_big_plan_task(world, big_plan)

    without = await run_command(world, tmp_path, BigPlanShow)
    with_tasks = await run_command(
        world, tmp_path, BigPlanShow, "--include-inbox-tasks"
    )

    assert "Pack boxes" not in without
    assert "Pack boxes" in with_tasks


async def test_shows_only_the_big_plans_asked_for(world: World, tmp_path: Path) -> None:
    """--filter-ref-ids narrows the list to the big plans named."""
    await a_big_plan(world, "Move house")
    second = await a_big_plan(world, "Learn Dutch")

    shown = await run_command(
        world, tmp_path, BigPlanShow, "--filter-ref-ids", str(second.ref_id)
    )

    assert "Learn Dutch" in shown
    assert "Move house" not in shown


async def test_shows_an_archived_big_plan_when_asked(
    world: World, tmp_path: Path
) -> None:
    """With --allow-archived an archived big plan is listed too."""
    big_plan = await a_big_plan(world, "Move house")
    await world.execute(
        BigPlanArchiveUseCase, BigPlanArchiveArgs(ref_id=big_plan.ref_id)
    )

    assert "Move house" not in await run_command(world, tmp_path, BigPlanShow)
    assert "Move house" in await run_command(
        world, tmp_path, BigPlanShow, "--allow-archived"
    )
