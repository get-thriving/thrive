"""Tests for archiving a metric."""

import pytest
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.metrics.sub.entry.root import MetricEntry
from jupiter.core.apps.metrics.testing.builders import (
    a_dressed_up_metric,
    a_metric,
    metric_entry_link,
    metric_link,
)
from jupiter.core.apps.metrics.use_case.archive import (
    MetricArchiveArgs,
    MetricArchiveUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World


async def test_a_metric_is_archived_with_its_entries_and_all_they_own(
    world: World,
) -> None:
    """Tags, contacts, notes and publishing, of the metric and its entries."""
    metric, entry = await a_dressed_up_metric(world)

    await world.execute(MetricArchiveUseCase, MetricArchiveArgs(ref_id=metric.ref_id))

    async with world.uow() as uow:
        stored = await uow.get_for(Metric).load_by_id(
            metric.ref_id, allow_archived=True
        )
        stored_entry = await uow.get_for(MetricEntry).load_by_id(
            entry.ref_id, allow_archived=True
        )
    assert stored.archived
    assert stored.archival_reason == JupiterArchivalReason.USER.value
    assert stored_entry.archived
    metric_left = await what_hangs_off(world, metric_link(metric))
    entry_left = await what_hangs_off(world, metric_entry_link(entry))
    assert metric_left["publish_entities"] == [True]
    assert entry_left["contact_links"] == [True]
    assert entry_left["publish_entities"] == [True]
    for left in (metric_left, entry_left):
        assert all(all(archived) for archived in left.values()), left


async def test_its_collection_tasks_are_archived_too(world: World) -> None:
    """None are left to do."""
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)

    await world.execute(MetricArchiveUseCase, MetricArchiveArgs(ref_id=metric.ref_id))

    assert (await what_hangs_off(world, metric_link(metric)))["inbox_tasks"] == [True]


async def test_a_reader_cannot_archive_it(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    metric = await a_metric(world)
    await invite(world, metric_link(metric), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            MetricArchiveUseCase, MetricArchiveArgs(ref_id=metric.ref_id), as_user=bob
        )
