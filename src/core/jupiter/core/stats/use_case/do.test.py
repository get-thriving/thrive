"""Tests for computing stats."""

from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    streak_marks_of,
    tasks_of,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import put_task_in_status
from jupiter.core.stats.use_case.do import StatsDoArgs, StatsDoUseCase
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.world import World


def _args(*targets: SyncTarget) -> StatsDoArgs:
    return StatsDoArgs(
        today=None,
        stats_targets=list(targets) if targets else None,
        filter_habit_ref_ids=None,
        filter_big_plan_ref_ids=None,
        filter_journal_ref_ids=None,
    )


async def test_all_the_workspace_has_on_is_computed(world: World) -> None:
    """When no targets are given."""
    habit = await a_habit(world)
    [task] = await tasks_of(world, habit)
    await put_task_in_status(world, task, InboxTaskStatus.DONE)

    await world.execute(StatsDoUseCase, _args())

    assert all(
        mark.statuses == {task.ref_id: InboxTaskStatus.DONE}
        for mark in await streak_marks_of(world, habit)
    )


async def test_only_what_the_user_asked_for_is_computed(world: World) -> None:
    """In their own workspace only."""
    habit = await a_habit(world)
    [task] = await tasks_of(world, habit)
    await put_task_in_status(world, task, InboxTaskStatus.DONE)
    bob = await another_user(world, "Bob")

    await world.execute(StatsDoUseCase, _args(SyncTarget.BIG_PLANS))
    await world.execute(StatsDoUseCase, _args(), as_user=bob)

    assert all(
        mark.statuses[task.ref_id] != InboxTaskStatus.DONE
        for mark in await streak_marks_of(world, habit)
    )
