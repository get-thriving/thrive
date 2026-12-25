"""Tests for the command that shows the todo tasks."""

from pathlib import Path

from jupiter.cli.command.todo_task_show import TodoTaskShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.todo.testing.builders import a_todo, todo_link
from jupiter.core.apps.todo.use_case.archive import (
    TodoTaskArchiveArgs,
    TodoTaskArchiveUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate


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


async def test_shows_what_hangs_off_a_todo_and_its_days(
    world: World, tmp_path: Path
) -> None:
    """A key todo, the days of its task, and its tags and contacts."""
    await world.set_workspace_feature(WorkspaceFeature.TODO_TASK, True)
    created = await a_todo(
        world,
        "Buy milk",
        is_key=True,
        actionable_date=ADate.from_str("2026-06-16"),
        due_date=ADate.from_str("2026-06-19"),
    )
    await dress_up(world, todo_link(created.new_todo_task), location=False, note=False)

    shown = await run_command(
        world,
        tmp_path,
        TodoTaskShow,
        "--include-inbox-tasks",
        "--include-tags",
        "--include-contacts",
    )

    assert [line.rstrip() for line in shown.splitlines()[1:3]] == [
        "┗━━ 🔧 #1 🔑 Buy milk",
        "    ┗━━ Regular Easy From 2026-06-16 Due at 2026-06-19 #home @Grace",
    ]


async def test_a_bare_archived_todo_is_a_line_alone(
    world: World, tmp_path: Path
) -> None:
    """With nothing asked for, an archived todo has nothing under it."""
    await world.set_workspace_feature(WorkspaceFeature.TODO_TASK, True)
    created = await a_todo(world, "Buy milk")
    await world.execute(
        TodoTaskArchiveUseCase,
        TodoTaskArchiveArgs(ref_id=created.new_todo_task.ref_id),
    )

    shown = await run_command(world, tmp_path, TodoTaskShow, "--allow-archived")

    assert [line.rstrip() for line in shown.splitlines()] == [
        "📝 Todo Tasks",
        "┗━━ #1 Buy milk",
    ]
