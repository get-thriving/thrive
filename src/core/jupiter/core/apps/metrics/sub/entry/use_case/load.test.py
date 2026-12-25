"""Tests for loading a metric entry."""

import pytest
from jupiter.core.apps.metrics.sub.entry.use_case.archive import (
    MetricEntryArchiveArgs,
    MetricEntryArchiveUseCase,
)
from jupiter.core.apps.metrics.sub.entry.use_case.load import (
    MetricEntryLoadArgs,
    MetricEntryLoadUseCase,
)
from jupiter.core.apps.metrics.testing.builders import a_metric, an_entry, metric_link
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_an_entry_is_loaded(world: World) -> None:
    """As it is."""
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)

    result = await world.execute(
        MetricEntryLoadUseCase,
        MetricEntryLoadArgs(ref_id=entry.ref_id, allow_archived=None),
    )

    assert result.metric_entry == entry


async def test_an_archived_entry_is_loaded_only_when_asked_for(world: World) -> None:
    """Otherwise it is not found."""
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)
    await world.execute(
        MetricEntryArchiveUseCase, MetricEntryArchiveArgs(ref_id=entry.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            MetricEntryLoadUseCase,
            MetricEntryLoadArgs(ref_id=entry.ref_id, allow_archived=False),
        )
    result = await world.execute(
        MetricEntryLoadUseCase,
        MetricEntryLoadArgs(ref_id=entry.ref_id, allow_archived=True),
    )
    assert result.metric_entry.archived


async def test_another_user_loads_an_entry_once_its_metric_is_shared(
    world: World,
) -> None:
    """Not before."""
    bob = await another_user(world)
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)
    args = MetricEntryLoadArgs(ref_id=entry.ref_id, allow_archived=None)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(MetricEntryLoadUseCase, args, as_user=bob)

    await invite(world, metric_link(metric), bob)
    result = await world.execute(MetricEntryLoadUseCase, args, as_user=bob)
    assert result.metric_entry.ref_id == entry.ref_id
