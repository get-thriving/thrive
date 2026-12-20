"""Tests for removing a metric."""

import pytest
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.metrics.service.remove import MetricRemoveService
from jupiter.core.apps.metrics.sub.entry.root import MetricEntry
from jupiter.core.apps.metrics.testing.builders import (
    a_dressed_up_metric,
    a_metric,
    metric_entry_link,
    metric_link,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_metric_is_removed_with_its_entries_and_all_they_own(
    world: World,
) -> None:
    """Tags, contacts, notes and publishing, of the metric and its entries."""
    metric, entry = await a_dressed_up_metric(world)

    async with world.uow() as uow:
        await MetricRemoveService().execute(
            world.domain_context(), uow, NoOpProgressReporter(), metric
        )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(Metric).load_by_id(metric.ref_id, allow_archived=True)
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(MetricEntry).load_by_id(entry.ref_id, allow_archived=True)
    for owner in (metric_link(metric), metric_entry_link(entry)):
        left = await what_hangs_off(world, owner)
        assert all(found == [] for found in left.values()), (owner, left)


async def test_its_collection_tasks_go_too(world: World) -> None:
    """Every one of them."""
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)
    assert (await what_hangs_off(world, metric_link(metric)))["inbox_tasks"] == [False]

    async with world.uow() as uow:
        await MetricRemoveService().execute(
            world.domain_context(), uow, NoOpProgressReporter(), metric
        )

    assert (await what_hangs_off(world, metric_link(metric)))["inbox_tasks"] == []
