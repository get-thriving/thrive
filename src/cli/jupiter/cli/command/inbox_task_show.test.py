"""Tests for the command that shows the inbox tasks."""

from pathlib import Path

from jupiter.cli.command.inbox_task_show import InboxTaskShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.chores.testing.builders import a_chore
from jupiter.core.apps.prm.testing.builders import a_person
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World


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
