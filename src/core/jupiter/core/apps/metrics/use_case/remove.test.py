"""Tests for removing a metric."""

import pytest
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.metrics.testing.builders import (
    a_dressed_up_metric,
    a_metric,
    metric_entry_link,
    metric_link,
)
from jupiter.core.apps.metrics.use_case.remove import (
    MetricRemoveArgs,
    MetricRemoveUseCase,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_metric_is_removed_with_all_it_owns(world: World) -> None:
    """Nothing of it or its entries is left."""
    metric, entry = await a_dressed_up_metric(world)

    await world.execute(MetricRemoveUseCase, MetricRemoveArgs(ref_id=metric.ref_id))

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(Metric).load_by_id(metric.ref_id, allow_archived=True)
    for owner in (metric_link(metric), metric_entry_link(entry)):
        left = await what_hangs_off(world, owner)
        assert all(found == [] for found in left.values()), left


async def test_a_reader_cannot_remove_it(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    metric = await a_metric(world)
    await invite(world, metric_link(metric), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            MetricRemoveUseCase, MetricRemoveArgs(ref_id=metric.ref_id), as_user=bob
        )
