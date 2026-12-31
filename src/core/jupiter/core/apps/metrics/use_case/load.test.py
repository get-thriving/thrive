"""Tests for loading a metric."""

from typing import Any

import pytest
from jupiter.core.apps.metrics.service.load import MetricLoadResult
from jupiter.core.apps.metrics.testing.builders import (
    a_metric,
    an_entry,
    metric_entry_link,
    metric_link,
)
from jupiter.core.apps.metrics.use_case.archive import (
    MetricArchiveArgs,
    MetricArchiveUseCase,
)
from jupiter.core.apps.metrics.use_case.load import (
    MetricLoadArgs,
    MetricLoadUseCase,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(
    world: World,
    ref_id: EntityId,
    *,
    as_user: EntityId | None = None,
    **overrides: Any,
) -> MetricLoadResult:
    fields: dict[str, Any] = {
        "ref_id": ref_id,
        "allow_archived": None,
        "allow_archived_entries": None,
        "collection_task_retrieve_offset": None,
    }
    fields.update(overrides)
    return await world.execute(
        MetricLoadUseCase, MetricLoadArgs(**fields), as_user=as_user
    )


async def test_a_metric_is_loaded_with_its_entries_and_access(
    world: World,
) -> None:
    """And its owner; the entries' contacts only when asked for."""
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)
    await dress_up(world, metric_entry_link(entry), location=False)

    result = await _load(world, metric.ref_id)
    detailed = await _load(world, metric.ref_id, include_entry_tags_and_contacts=True)

    assert result.metric == metric
    assert [it.ref_id for it in result.metric_entries] == [entry.ref_id]
    assert result.metric_entry_contacts is None
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER
    assert detailed.metric_entry_contacts is not None
    assert entry.ref_id in detailed.metric_entry_contacts


async def test_an_archived_metric_is_loaded_only_when_asked_for(
    world: World,
) -> None:
    """With its archived entries, when those are asked for too."""
    metric = await a_metric(world)
    await an_entry(world, metric.ref_id)
    await world.execute(MetricArchiveUseCase, MetricArchiveArgs(ref_id=metric.ref_id))

    with pytest.raises(EntityNotFoundError):
        await _load(world, metric.ref_id, allow_archived=False)
    bare = await _load(world, metric.ref_id, allow_archived=True)
    full = await _load(
        world, metric.ref_id, allow_archived=True, allow_archived_entries=True
    )
    assert bare.metric.archived
    assert bare.metric_entries == []
    assert len(full.metric_entries) == 1


async def test_another_user_loads_my_metric_once_shared(world: World) -> None:
    """With its entries and the access they were given."""
    bob = await another_user(world)
    metric = await a_metric(world)
    await an_entry(world, metric.ref_id)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, metric.ref_id, as_user=bob)

    await invite(world, metric_link(metric), bob)
    result = await _load(world, metric.ref_id, as_user=bob)
    assert len(result.metric_entries) == 1
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
