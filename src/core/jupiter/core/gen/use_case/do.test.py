"""Tests for generating tasks."""

import pytest
from jupiter.core.apps.habits.testing.builders import a_habit, tasks_of
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.common.sub.inbox_tasks.service.remove import InboxTaskRemoveService
from jupiter.core.gen.use_case.do import GenDoArgs, GenDoUseCase
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.base.adate import ADate
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.use_case import UnavailableForContextError


def _args(targets: list[SyncTarget] | None, today: ADate | None = None) -> GenDoArgs:
    return GenDoArgs(
        gen_even_if_not_modified=False,
        today=today,
        gen_targets=targets,
        period=None,
        filter_aspect_ref_ids=None,
        filter_habit_ref_ids=None,
        filter_chore_ref_ids=None,
        filter_metric_ref_ids=None,
        filter_person_ref_ids=None,
        filter_slack_task_ref_ids=None,
        filter_email_task_ref_ids=None,
    )


async def test_all_the_workspace_has_on_is_generated(world: World) -> None:
    """For the day asked for, today when none is."""
    habit = await a_habit(world)
    [task] = await tasks_of(world, habit)
    async with world.uow() as uow:
        await InboxTaskRemoveService().do_it(
            world.domain_context(), uow, NoOpProgressReporter(), task
        )

    await world.execute(GenDoUseCase, _args(None))
    await world.execute(
        GenDoUseCase, _args([SyncTarget.HABITS], ADate.from_str("2026-06-25"))
    )

    timelines = sorted(t.recurring_timeline or "" for t in await tasks_of(world, habit))
    assert len(timelines) == 2
    assert timelines[0] == task.recurring_timeline


async def test_each_user_generates_in_their_own_workspace(world: World) -> None:
    """Not in another."""
    habit = await a_habit(world)
    bob = await another_user(world, "Bob")

    await world.execute(
        GenDoUseCase,
        _args([SyncTarget.HABITS], ADate.from_str("2026-06-25")),
        as_user=bob,
    )

    assert len(await tasks_of(world, habit)) == 1


async def test_a_target_the_workspace_does_not_have_is_refused(world: World) -> None:
    """Email tasks are never on."""
    with pytest.raises(UnavailableForContextError, match="email-tasks"):
        await world.execute(GenDoUseCase, _args([SyncTarget.EMAIL_TASKS]))


async def test_when_no_day_is_asked_for_it_is_the_one_of_the_user(
    world: World,
) -> None:
    """Which in the evening in New York is not the one in UTC."""
    habit = await a_habit(world, period=RecurringTaskPeriod.DAILY)
    await spend_the_evening_in_new_york(world)

    await world.execute(GenDoUseCase, _args([SyncTarget.HABITS]))

    [task, _] = await tasks_of(world, habit)
    assert task.due_date == ADate.from_str("2026-06-30")
