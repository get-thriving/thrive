"""Tests for the command that shows the inbox tasks."""

from pathlib import Path

from jupiter.cli.command.inbox_task_show import InboxTaskShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.big_plans.use_case.archive import (
    BigPlanArchiveArgs,
    BigPlanArchiveUseCase,
)
from jupiter.core.apps.chores.testing.builders import a_chore
from jupiter.core.apps.habits.testing.builders import a_habit
from jupiter.core.apps.metrics.testing.builders import a_metric
from jupiter.core.apps.prm.testing.builders import a_person
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan_task
from jupiter.core.features import WorkspaceFeature
from jupiter.core.push_integrations.testing.builders import (
    a_slack_task,
    an_email_task,
    with_push_integrations,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate


async def test_shows_each_task_with_where_it_came_from(
    world: World, tmp_path: Path
) -> None:
    """A task names the kind and the entity it came from, and when it is due."""
    await a_chore(world, "Water the plants")

    shown = await run_command(world, tmp_path, InboxTaskShow)

    assert shown.splitlines()[:3] == [
        "📥 Inbox Tasks",
        "┗━━ 🔧 #1 Water the plants 2026:W25",
        "    ┗━━ Chore Regular Easy From @Water the plants Due at 2026-06-21",
    ]


async def test_names_the_person_a_task_is_for_by_their_contact(
    world: World, tmp_path: Path
) -> None:
    """A catch-up task comes from the person, who is named by their contact."""
    await world.set_workspace_feature(WorkspaceFeature.PRM, True)
    await a_person(world, "Grace Hopper", catch_up_period=RecurringTaskPeriod.MONTHLY)

    shown = await run_command(world, tmp_path, InboxTaskShow)

    assert "Person Regular Easy From @Grace Hopper" in shown


async def test_shows_only_the_tasks_of_the_kinds_asked_for(
    world: World, tmp_path: Path
) -> None:
    """--filter-namespace narrows the list to the tasks from those sources."""
    await world.set_workspace_feature(WorkspaceFeature.TODO_TASK, True)
    await a_chore(world, "Water the plants")
    await a_todo(world, "Buy milk")

    shown = await run_command(
        world, tmp_path, InboxTaskShow, "--filter-namespace", "TodoTask:std"
    )

    assert "Buy milk" in shown
    assert "Water the plants" not in shown


async def test_names_the_entity_each_task_came_from(
    world: World, tmp_path: Path
) -> None:
    """A habit, a big plan, a metric, a Slack message and an email each."""
    await with_push_integrations(world)
    await a_habit(world, "Read a book")
    await a_big_plan_task(world, await a_big_plan(world, "Move house"))
    await a_metric(world, "Weight", collection_period=RecurringTaskPeriod.WEEKLY)
    await a_slack_task(world, "Can you review the plan?")
    await an_email_task(world, "Lunch on Friday?")

    shown = await run_command(world, tmp_path, InboxTaskShow)

    for parent in ("Read a book", "Move house", "Weight"):
        assert f"From @{parent}" in shown, parent
    assert "Big Plan Regular Easy From @Move house" in shown
    assert "Slack Task Regular Easy From @Respond to test-user" in shown
    assert "Email Task Regular Easy From @Respond to message" in shown


async def test_marks_a_key_task_and_when_it_can_start(
    world: World, tmp_path: Path
) -> None:
    """A key task is marked, and says the day it can be started from."""
    await world.set_workspace_feature(WorkspaceFeature.TODO_TASK, True)
    await a_todo(
        world, "Buy milk", is_key=True, actionable_date=ADate.from_str("2026-06-16")
    )

    shown = await run_command(world, tmp_path, InboxTaskShow)

    assert "🔑 Buy milk" in shown
    assert "From 2026-06-16" in shown


async def test_shows_an_archived_task_when_asked(world: World, tmp_path: Path) -> None:
    """The tasks of an archived big plan are archived with it."""
    big_plan = await a_big_plan(world, "Move house")
    await a_big_plan_task(world, big_plan)
    await world.execute(
        BigPlanArchiveUseCase, BigPlanArchiveArgs(ref_id=big_plan.ref_id)
    )

    assert "Move house" not in await run_command(world, tmp_path, InboxTaskShow)
    assert "Move house" in await run_command(
        world, tmp_path, InboxTaskShow, "--allow-archived"
    )
