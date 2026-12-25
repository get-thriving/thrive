"""Tests for recording an entry of a metric."""

import pytest
from jupiter.core.apps.metrics.sub.entry.root import MetricEntry
from jupiter.core.apps.metrics.testing.builders import (
    a_metric,
    an_entry,
    metric_entry_link,
    metric_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    status_of,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate


async def test_an_entry_is_recorded_on_its_day(world: World) -> None:
    """In its metric, owned by the metric's owner."""
    metric = await a_metric(world)

    entry = await an_entry(world, metric.ref_id, 70.5, "2026-06-01")

    async with world.uow() as uow:
        stored = await uow.get_for(MetricEntry).load_by_id(entry.ref_id)
    status = await status_of(world, metric_entry_link(entry), world.user_ref_id)
    assert stored == entry
    assert entry.metric.ref_id == metric.ref_id
    assert entry.collection_time == ADate.from_str("2026-06-01")
    assert entry.value == 70.5
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_an_entry_without_a_day_is_for_today(world: World) -> None:
    """The day it is recorded on."""
    metric = await a_metric(world)

    entry = await an_entry(world, metric.ref_id, collection_time=None)

    assert entry.collection_time == world.time.get_current_date()


async def test_a_writer_records_entries_that_the_metrics_owner_owns(
    world: World,
) -> None:
    """A reader records none."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    metric = await a_metric(world)
    await invite(world, metric_link(metric), bob, level=AccessLevel.READER)
    await invite(world, metric_link(metric), grace, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await an_entry(world, metric.ref_id, as_user=bob)
    entry = await an_entry(world, metric.ref_id, as_user=grace)

    owner = await status_of(world, metric_entry_link(entry), world.user_ref_id)
    writer = await status_of(world, metric_entry_link(entry), grace)
    assert owner is not None
    assert owner.access_level == AccessLevel.OWNER
    assert writer is not None
    assert writer.access_level == AccessLevel.WRITER
