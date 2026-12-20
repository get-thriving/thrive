"""Tests for removing a metric entry."""

import pytest
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.metrics.sub.entry.root import MetricEntry
from jupiter.core.apps.metrics.sub.entry.use_case.remove import (
    MetricEntryRemoveArgs,
    MetricEntryRemoveUseCase,
)
from jupiter.core.apps.metrics.testing.builders import (
    a_dressed_up_metric,
    a_metric,
    an_entry,
    metric_entry_link,
    metric_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_an_entry_is_removed_with_all_it_owns(world: World) -> None:
    """Its metric stays as it was."""
    metric, entry = await a_dressed_up_metric(world)

    await world.execute(
        MetricEntryRemoveUseCase, MetricEntryRemoveArgs(ref_id=entry.ref_id)
    )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(MetricEntry).load_by_id(entry.ref_id, allow_archived=True)
        await uow.get_for(Metric).load_by_id(metric.ref_id)
    left = await what_hangs_off(world, metric_entry_link(entry))
    assert all(found == [] for found in left.values()), left


async def test_a_reader_cannot_remove_it(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)
    await invite(world, metric_link(metric), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            MetricEntryRemoveUseCase,
            MetricEntryRemoveArgs(ref_id=entry.ref_id),
            as_user=bob,
        )
