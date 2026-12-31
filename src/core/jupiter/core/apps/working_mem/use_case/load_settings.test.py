"""Tests for loading the settings of the working memory."""

from jupiter.core.apps.working_mem.testing.builders import store_cleanup_task
from jupiter.core.apps.working_mem.use_case.load_settings import (
    WorkingMemLoadSettingsArgs,
    WorkingMemLoadSettingsUseCase,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_todo_task
from jupiter.core.testing.world import World


async def test_the_settings_signing_up_made_are_loaded(world: World) -> None:
    """Daily, scheduled like easy work, with no clean up tasks yet."""
    result = await world.execute(
        WorkingMemLoadSettingsUseCase, WorkingMemLoadSettingsArgs()
    )

    assert result.generation_period == RecurringTaskPeriod.DAILY
    assert result.cleanup_task_scheduling_params == SchedulingParams.default_for(
        Difficulty.EASY
    )
    assert result.clean_up_inbox_tasks == []


async def test_the_clean_up_tasks_come_along(world: World) -> None:
    """Only those, archived ones too, and not other inbox tasks."""
    await a_todo_task(world)
    first = await store_cleanup_task(world, world.time.get_current_time())
    world.time.advance(days=7)
    second = await store_cleanup_task(world, world.time.get_current_time())

    result = await world.execute(
        WorkingMemLoadSettingsUseCase, WorkingMemLoadSettingsArgs()
    )

    assert sorted(task.ref_id for task in result.clean_up_inbox_tasks) == sorted(
        [first.ref_id, second.ref_id]
    )
