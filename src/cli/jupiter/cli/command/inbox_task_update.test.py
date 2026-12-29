"""Tests for the command that updates an inbox task.

When the update finishes the task, the CLI says what it scored after the command
is done.
"""

from pathlib import Path

import pytest
from jupiter.cli.command.inbox_task_update import InboxTaskUpdate
from jupiter.cli.testing.commands import run_command
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_todo_task
from jupiter.core.features import UserFeature
from jupiter.core.testing.world import World
from jupiter.core.users.use_case.change_feature_flags import (
    UserChangeFeatureFlagsArgs,
    UserChangeFeatureFlagsUseCase,
)

_RANDINT = "jupiter.core.gamification.score_log_entry.random.randint"


@pytest.fixture(name="gamification", autouse=True)
async def _gamification(world: World) -> None:
    """The scores are for the users who turned them on; the tests' user does."""
    await world.execute(
        UserChangeFeatureFlagsUseCase,
        UserChangeFeatureFlagsArgs(feature_flags={UserFeature.GAMIFICATION}),
    )


@pytest.fixture(name="no_lucky_puppy")
def _no_lucky_puppy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_RANDINT, lambda a, b: 99)


async def _without_gamification(world: World) -> None:
    await world.execute(
        UserChangeFeatureFlagsUseCase, UserChangeFeatureFlagsArgs(feature_flags=set())
    )


async def _load(world: World, task: InboxTask) -> InboxTask:
    async with world.uow() as uow:
        return await uow.get_for(InboxTask).load_by_id(task.ref_id)


@pytest.mark.usefixtures("no_lucky_puppy")
async def test_cheers_a_task_done(world: World, tmp_path: Path) -> None:
    """An easy task done is worth a point, and the totals for the day and week."""
    task = await a_todo_task(world, "Buy milk")

    shown = await run_command(
        world,
        tmp_path,
        InboxTaskUpdate,
        "--ref-id",
        str(task.ref_id),
        "--status",
        "done",
    )

    assert (await _load(world, task)).status == InboxTaskStatus.DONE
    assert shown == (
        "⭐ Great! You scored 1 point! "
        "Which brings your total for today to 1 and for this week to 1. "
        "🔥 It's day 1 of your streak!"
    )


@pytest.mark.usefixtures("no_lucky_puppy")
async def test_commiserates_on_a_task_not_done(world: World, tmp_path: Path) -> None:
    """A task given up loses the point it would have won."""
    task = await a_todo_task(world, "Buy milk")

    shown = await run_command(
        world,
        tmp_path,
        InboxTaskUpdate,
        "--ref-id",
        str(task.ref_id),
        "--status",
        "not-done",
    )

    assert shown.startswith("😿 snap! You lost 1 point! ")


async def test_tells_of_a_lucky_puppy_bonus(
    world: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Now and then a task done is worth a bonus, and the CLI says so."""
    monkeypatch.setattr(_RANDINT, lambda a, b: 0)
    task = await a_todo_task(world, "Buy milk")

    shown = await run_command(
        world,
        tmp_path,
        InboxTaskUpdate,
        "--ref-id",
        str(task.ref_id),
        "--status",
        "done",
    )

    assert shown.startswith(
        "⭐ Great! You scored 2 points! You got a 🐶lucky puppy🐶 bonus! "
    )


@pytest.mark.usefixtures("no_lucky_puppy")
async def test_tells_of_a_new_day_of_the_streak_once(
    world: World, tmp_path: Path
) -> None:
    """The second task of the day scores, but the day already counts."""
    shown = [
        await run_command(
            world,
            tmp_path,
            InboxTaskUpdate,
            "--ref-id",
            str((await a_todo_task(world, name)).ref_id),
            "--status",
            "done",
        )
        for name in ("Buy milk", "Call the bank")
    ]

    assert ["🔥" in text for text in shown] == [True, False]


async def test_says_nothing_for_an_update_that_scores_nothing(
    world: World, tmp_path: Path
) -> None:
    """A new name and a new Eisenhower box are saved, with nothing to say."""
    task = await a_todo_task(world, "Buy milk")

    shown = await run_command(
        world,
        tmp_path,
        InboxTaskUpdate,
        "--ref-id",
        str(task.ref_id),
        "--name",
        "Buy oat milk",
        "--eisen",
        "important",
    )

    assert shown.strip() == ""
    saved = await _load(world, task)
    assert str(saved.name) == "Buy oat milk"
    assert saved.eisen.value == "important"


async def test_says_nothing_without_gamification(world: World, tmp_path: Path) -> None:
    """A user who keeps no score is told none."""
    await _without_gamification(world)
    task = await a_todo_task(world, "Buy milk")

    shown = await run_command(
        world,
        tmp_path,
        InboxTaskUpdate,
        "--ref-id",
        str(task.ref_id),
        "--status",
        "done",
    )

    assert shown.strip() == ""
    assert (await _load(world, task)).status == InboxTaskStatus.DONE
