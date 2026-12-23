"""Tests for the command that shows the todo tasks."""

from pathlib import Path

from jupiter.cli.command.todo_task_show import TodoTaskShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World


async def test_shows_each_todo_with_its_aspect_when_asked(
    world: World, tmp_path: Path
) -> None:
    """With --include-life-plan a todo names the aspect it is for."""
    await world.set_workspace_feature(WorkspaceFeature.TODO_TASK, True)
    await a_todo(world, "Buy milk")

    shown = await run_command(world, tmp_path, TodoTaskShow, "--include-life-plan")

    assert shown.splitlines()[:3] == [
        "📝 Todo Tasks",
        "┗━━ #1 Buy milk",
        "    ┗━━ In Aspect Life",
    ]


async def test_takes_the_status_and_box_from_the_inbox_task_when_asked(
    world: World, tmp_path: Path
) -> None:
    """With --include-inbox-tasks a todo shows the status, box and difficulty
    of its task."""
    await world.set_workspace_feature(WorkspaceFeature.TODO_TASK, True)
    await a_todo(world, "Buy milk")

    shown = await run_command(world, tmp_path, TodoTaskShow, "--include-inbox-tasks")

    assert shown.splitlines()[:3] == [
        "📝 Todo Tasks",
        "┗━━ 🔧 #1 Buy milk",
        "    ┗━━ Regular Easy",
    ]
