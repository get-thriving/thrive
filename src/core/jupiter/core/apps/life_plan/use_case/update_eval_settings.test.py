"""Tests for changing how a life plan is evaluated."""

from typing import Any

import pytest
from jupiter.core.apps.life_plan.eval_approach import LifePlanEvalApproach
from jupiter.core.apps.life_plan.testing.builders import (
    change_eval_settings,
    eval_tasks_of,
    the_life_plan,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import Schedulability
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import NEW_YORK, move_to
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError

_MONTHLY = RecurringTaskPeriod.MONTHLY
_YEARLY = RecurringTaskPeriod.YEARLY

_WITH_TASKS: dict[str, Any] = {
    "eval_approach": LifePlanEvalApproach.TASK,
    "eval_periods": [_MONTHLY, _YEARLY],
    "eval_task_eisen": Eisen.IMPORTANT,
    "eval_task_difficulty": Difficulty.HARD,
    "eval_task_generation_in_advance_days": {_MONTHLY: 7, _YEARLY: 30},
}


def _live(tasks: list[InboxTask]) -> list[InboxTask]:
    return sorted(
        (task for task in tasks if not task.archived),
        key=lambda task: str(task.due_date),
    )


async def test_with_tasks_an_eval_task_is_made_for_each_period(world: World) -> None:
    """Due at the end of the period, actionable the days in advance before."""
    await change_eval_settings(world, **_WITH_TASKS)

    monthly, yearly = _live(await eval_tasks_of(world))

    assert monthly.due_date == ADate.from_str("2026-06-30")
    assert monthly.actionable_date == ADate.from_str("2026-06-23")
    assert yearly.due_date == ADate.from_str("2026-12-31")
    assert yearly.actionable_date == ADate.from_str("2026-12-01")
    assert {task.eisen for task in (monthly, yearly)} == {Eisen.IMPORTANT}
    assert {task.difficulty for task in (monthly, yearly)} == {Difficulty.HARD}


async def test_the_tasks_of_periods_dropped_are_archived(world: World) -> None:
    """And all of them when evaluating stops."""
    await change_eval_settings(world, **_WITH_TASKS)

    await change_eval_settings(
        world,
        eval_periods=[_YEARLY],
        eval_task_generation_in_advance_days={_YEARLY: 30},
    )
    only_yearly = _live(await eval_tasks_of(world))
    await change_eval_settings(
        world,
        eval_approach=LifePlanEvalApproach.NONE,
        eval_periods=[],
        eval_task_eisen=None,
        eval_task_difficulty=None,
        eval_task_generation_in_advance_days={},
    )

    assert [task.due_date for task in only_yearly] == [ADate.from_str("2026-12-31")]
    assert _live(await eval_tasks_of(world)) == []
    assert len(await eval_tasks_of(world)) == 2


async def test_the_scheduling_of_eval_tasks_is_changed(world: World) -> None:
    """On its own."""
    await change_eval_settings(
        world,
        schedulability=Schedulability.SCHEDULABLE,
        scheduling_event_duration_mins=45,
        scheduling_event_count=2,
    )

    params = (await the_life_plan(world)).eval_task_scheduling_params
    assert params.event_duration_mins == 45
    assert params.event_count == 2


async def test_settings_that_do_not_fit_change_nothing(world: World) -> None:
    """Nor make any task."""
    with pytest.raises(InputValidationError):
        await change_eval_settings(world, **{**_WITH_TASKS, "eval_task_eisen": None})

    assert (await the_life_plan(world)).eval_approach == LifePlanEvalApproach.NONE
    assert await eval_tasks_of(world) == []


async def test_life_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await change_eval_settings(world, **_WITH_TASKS)


async def test_the_eval_tasks_go_by_the_day_of_the_user(world: World) -> None:
    """Seven days on it is still June in New York, and the month's task is June's."""
    await move_to(world, NEW_YORK)
    # The 23rd in New York and the 24th in UTC, seven days on from which is July.
    world.time.set(Timestamp.from_components(2026, 6, 24, 1, 0))

    await change_eval_settings(
        world,
        **{
            **_WITH_TASKS,
            "eval_periods": [_MONTHLY],
            "eval_task_generation_in_advance_days": {_MONTHLY: 7},
        },
    )

    [monthly] = _live(await eval_tasks_of(world))
    assert monthly.due_date == ADate.from_str("2026-06-30")
