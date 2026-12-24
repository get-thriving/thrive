"""Tests for loading an entry of a published metric, as anyone."""

import pytest
from jupiter.core.apps.metrics.sub.entry.use_case.archive import (
    MetricEntryArchiveArgs,
    MetricEntryArchiveUseCase,
)
from jupiter.core.apps.metrics.sub.entry.use_case.load_public_from_metric import (
    MetricEntryLoadPublicFromMetricArgs,
    MetricEntryLoadPublicFromMetricUseCase,
)
from jupiter.core.apps.metrics.testing.builders import (
    a_metric,
    an_entry,
    metric_entry_link,
    metric_link,
)
from jupiter.core.common.sub.publish.sub.entity.root import PublishEntity
from jupiter.core.common.sub.publish.testing.builders import (
    publish_entity,
    published_from_another_workspace,
)
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(world: World, published: PublishEntity, ref_id: EntityId) -> None:
    await world.execute(
        MetricEntryLoadPublicFromMetricUseCase,
        MetricEntryLoadPublicFromMetricArgs(
            external_id=published.external_id, ref_id=ref_id
        ),
        as_user=AS_GUEST,
    )


async def test_an_entry_of_a_published_metric_is_loaded_by_anyone(
    world: World,
) -> None:
    """Without being published itself."""
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)
    published = await publish_entity(world, metric_link(metric), activate=True)

    result = await world.execute(
        MetricEntryLoadPublicFromMetricUseCase,
        MetricEntryLoadPublicFromMetricArgs(
            external_id=published.external_id, ref_id=entry.ref_id
        ),
        as_user=AS_GUEST,
    )

    assert result.metric_entry.ref_id == entry.ref_id
    assert result.publish_entity is None


async def test_an_entry_of_another_metric_is_not_loaded(world: World) -> None:
    """Publishing one metric does not publish the entries of another."""
    weight = await a_metric(world, "Weight")
    steps = await a_metric(world, "Steps")
    entry = await an_entry(world, steps.ref_id)
    published = await publish_entity(world, metric_link(weight), activate=True)

    with pytest.raises(InputValidationError, match="does not belong"):
        await _load(world, published, entry.ref_id)


async def test_a_draft_metric_shows_no_entries(world: World) -> None:
    """Only a live one."""
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)
    draft = await publish_entity(world, metric_link(metric))

    with pytest.raises(InputValidationError, match="not active"):
        await _load(world, draft, entry.ref_id)


async def test_a_published_entry_is_not_a_metric(world: World) -> None:
    """Its own publishing goes through the entry's load."""
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)
    published = await publish_entity(world, metric_entry_link(entry), activate=True)

    with pytest.raises(InputValidationError, match="does not refer to a metric"):
        await _load(world, published, entry.ref_id)


async def test_an_archived_entry_is_not_loaded(world: World) -> None:
    """Even from a live metric."""
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)
    published = await publish_entity(world, metric_link(metric), activate=True)
    await world.execute(
        MetricEntryArchiveUseCase, MetricEntryArchiveArgs(ref_id=entry.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await _load(world, published, entry.ref_id)


async def test_one_published_from_another_workspace_is_not_loaded(
    world: World,
) -> None:
    """Whatever the publishing says, only the workspace's own is shown."""

    async def theirs(u: EntityId) -> EntityLink:
        return metric_link(await a_metric(world, as_user=u))

    published = await published_from_another_workspace(world, theirs)

    with pytest.raises(InputValidationError, match="does not refer to a workspace"):
        await _load(world, published, EntityId("1"))
