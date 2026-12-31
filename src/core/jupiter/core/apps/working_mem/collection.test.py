"""Tests for the working memory of a workspace."""

import pytest
from jupiter.core.apps.working_mem.collection import WorkingMemCollection
from jupiter.core.apps.working_mem.testing.builders import the_collection
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


def _a_collection(
    period: RecurringTaskPeriod = RecurringTaskPeriod.DAILY,
) -> WorkingMemCollection:
    return WorkingMemCollection.new_working_mem_collection(
        make_domain_context(),
        workspace_ref_id=EntityId("2"),
        generation_period=period,
        cleanup_task_scheduling_params=SchedulingParams.default_for(Difficulty.EASY),
    )


@pytest.mark.parametrize(
    "period", [RecurringTaskPeriod.DAILY, RecurringTaskPeriod.WEEKLY]
)
def test_a_collection_is_made_daily_or_weekly(period: RecurringTaskPeriod) -> None:
    """For a workspace."""
    collection = _a_collection(period)

    assert collection.workspace.ref_id == EntityId("2")
    assert collection.generation_period == period


@pytest.mark.parametrize(
    "period",
    [
        RecurringTaskPeriod.MONTHLY,
        RecurringTaskPeriod.QUARTERLY,
        RecurringTaskPeriod.YEARLY,
    ],
)
def test_a_longer_period_is_refused(period: RecurringTaskPeriod) -> None:
    """When made and when changed."""
    with pytest.raises(InputValidationError, match="Invalid period"):
        _a_collection(period)
    with pytest.raises(InputValidationError, match="Invalid period"):
        _a_collection().update(
            make_domain_context(),
            generation_period=UpdateAction.change_to(period),
            cleanup_task_scheduling_params=UpdateAction.do_nothing(),
        )


def test_an_update_changes_only_what_it_names() -> None:
    """The rest stays as it was."""
    collection = _a_collection()
    not_schedulable = SchedulingParams.not_schedulable()

    weekly = collection.update(
        make_domain_context(),
        generation_period=UpdateAction.change_to(RecurringTaskPeriod.WEEKLY),
        cleanup_task_scheduling_params=UpdateAction.do_nothing(),
    )
    unscheduled = collection.update(
        make_domain_context(),
        generation_period=UpdateAction.do_nothing(),
        cleanup_task_scheduling_params=UpdateAction.change_to(not_schedulable),
    )

    assert weekly.generation_period == RecurringTaskPeriod.WEEKLY
    assert weekly.cleanup_task_scheduling_params == (
        collection.cleanup_task_scheduling_params
    )
    assert unscheduled.generation_period == RecurringTaskPeriod.DAILY
    assert unscheduled.cleanup_task_scheduling_params == not_schedulable


async def test_each_workspace_has_a_daily_one(world: World) -> None:
    """Signing up makes it."""
    collection = await the_collection(world)

    assert collection.workspace.ref_id == world.workspace_ref_id
    assert collection.generation_period == RecurringTaskPeriod.DAILY
