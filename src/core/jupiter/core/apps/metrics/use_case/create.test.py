"""Tests for creating a metric."""

import pytest
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.metrics.testing.builders import a_metric, metric_link
from jupiter.core.apps.metrics.unit import MetricUnit
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import status_of
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.base.adate import ADate
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_metric_without_collection_has_no_tasks(world: World) -> None:
    """It is owned by its maker, and nothing is to be collected."""
    metric = await a_metric(world, metric_unit=MetricUnit.WEIGHT)

    async with world.uow() as uow:
        stored = await uow.get_for(Metric).load_by_id(metric.ref_id)
        tasks = await uow.get_for(InboxTask).find_all_generic(
            allow_archived=True, owner=metric_link(metric)
        )
    status = await status_of(world, metric_link(metric), world.user_ref_id)
    assert stored == metric
    assert stored.collection_params is None
    assert stored.metric_unit == MetricUnit.WEIGHT
    assert tasks == []
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_a_collected_metric_gets_its_first_collection_task(
    world: World,
) -> None:
    """Regular and easy unless told otherwise."""
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)

    async with world.uow() as uow:
        (task,) = await uow.get_for(InboxTask).find_all_generic(
            allow_archived=True, owner=metric_link(metric)
        )
    assert metric.collection_params is not None
    assert metric.collection_params.period == RecurringTaskPeriod.DAILY
    assert metric.collection_params.eisen == Eisen.REGULAR
    assert metric.collection_params.difficulty == Difficulty.EASY
    assert str(task.name).startswith("Collect value for metric Weight")


async def test_metrics_need_the_feature(world: World) -> None:
    """Without it there are none to make."""
    await world.set_workspace_feature(WorkspaceFeature.METRICS, False)

    with pytest.raises(UnavailableForContextError):
        await a_metric(world)


async def test_the_first_collection_task_is_for_the_day_of_the_user(
    world: World,
) -> None:
    """Not the one it already is in UTC."""
    await spend_the_evening_in_new_york(world)

    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)

    async with world.uow() as uow:
        (task,) = await uow.get_for(InboxTask).find_all_generic(
            allow_archived=True, owner=metric_link(metric)
        )
    assert task.due_date == ADate.from_str("2026-06-30")
