"""Tests for the command that reports on what was done in a period."""

from pathlib import Path

from jupiter.cli.command.report import Report
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.big_plans.testing.builders import a_big_plan, put_in_status
from jupiter.core.apps.chores.testing.builders import a_chore
from jupiter.core.apps.habits.testing.builders import a_habit
from jupiter.core.apps.life_plan.testing.builders import a_goal, an_aspect
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan_task,
    a_todo_task,
    put_task_in_status,
)
from jupiter.core.features import UserFeature, WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.core.users.use_case.change_feature_flags import (
    UserChangeFeatureFlagsArgs,
    UserChangeFeatureFlagsUseCase,
)
from jupiter.framework.base.adate import ADate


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


async def test_shows_the_scores_when_the_user_plays(
    world: World, tmp_path: Path
) -> None:
    """With gamification on, the report starts with the user's scores."""
    await world.execute(
        UserChangeFeatureFlagsUseCase,
        UserChangeFeatureFlagsArgs(feature_flags={UserFeature.GAMIFICATION}),
    )

    shown = await run_command(world, tmp_path, Report, "--period", "weekly")

    assert "💪 Scores:" in shown.split("🌍 Global:")[0]


async def test_breaks_the_period_down_by_aspect_and_goal(
    world: World, tmp_path: Path
) -> None:
    """Each is named, with its big plans under it."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    await a_big_plan(
        world, "Train", aspect_ref_id=health.ref_id, goal_ref_id=marathon.ref_id
    )

    shown = await run_command(
        world,
        tmp_path,
        Report,
        "--period",
        "weekly",
        "--breakdowns",
        "aspects",
        "--breakdowns",
        "goals",
    )

    aspects, goals = shown.split("💡 By Aspects:")[1].split("🎯 By Goals:")
    assert "Health" in aspects
    assert "🌍 Big Plans:" in aspects
    assert "Run a marathon" in goals


async def test_counts_the_tasks_of_each_habit_and_chore(
    world: World, tmp_path: Path
) -> None:
    """In a table for each period, the habit and the chore in the weekly one."""
    await a_habit(world, "Read a book")
    await a_chore(world, "Water the plants")

    shown = await run_command(
        world,
        tmp_path,
        Report,
        "--period",
        "weekly",
        "--breakdowns",
        "habits",
        "--breakdowns",
        "chores",
    )

    habits, chores = shown.split("💪 By Habits:")[1].split("♻️ By Chores:")
    (habit_row,) = [line for line in habits.splitlines() if "Read a book" in line]
    assert [cell.strip() for cell in habit_row.split("│")[3:-1]] == [
        "1",
        "1",
        "0",
        "0 (0%)",
        "0 (0%)",
    ]
    assert "Water the plants" in chores
    assert habits.index("Weekly") < habits.index("Read a book")


async def test_counts_the_tasks_of_each_big_plan_the_first_to_start_first(
    world: World, tmp_path: Path
) -> None:
    """A big plan with no date to start comes after the ones with one."""
    for big_plan in (
        await a_big_plan(world, "Learn Dutch"),
        await a_big_plan(
            world, "Move house", actionable_date=ADate.from_str("2026-06-10")
        ),
    ):
        await a_big_plan_task(world, big_plan)

    shown = await run_command(
        world, tmp_path, Report, "--period", "weekly", "--breakdowns", "big-plans"
    )

    by_big_plan = shown.split("🌍 By Big Plan:")[1]
    assert by_big_plan.index("Move house") < by_big_plan.index("Learn Dutch")


async def test_leaves_out_what_the_workspace_does_not_use(
    world: World, tmp_path: Path
) -> None:
    """No big plans, no life plan, no habits and no chores, so none of theirs."""
    for feature in (
        WorkspaceFeature.BIG_PLANS,
        WorkspaceFeature.LIFE_PLAN,
        WorkspaceFeature.HABITS,
        WorkspaceFeature.CHORES,
    ):
        await world.set_workspace_feature(feature, False)

    shown = await run_command(
        world,
        tmp_path,
        Report,
        "--period",
        "weekly",
        *[
            arg
            for breakdown in (
                "global",
                "aspects",
                "periods",
                "habits",
                "chores",
                "big-plans",
            )
            for arg in ("--breakdowns", breakdown)
        ],
        "--breakdown-period",
        "daily",
    )

    assert "🌍 Global:" in shown
    assert "⌛ By Periods:" in shown
    for left_out in ("Big Plan", "By Aspects", "By Habits", "By Chores"):
        assert left_out not in shown
