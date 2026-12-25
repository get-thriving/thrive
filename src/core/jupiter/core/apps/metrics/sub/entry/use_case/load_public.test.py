"""Tests for loading a published metric entry, as anyone."""

import pytest
from jupiter.core.apps.metrics.sub.entry.use_case.load_public import (
    MetricEntryLoadPublicArgs,
    MetricEntryLoadPublicUseCase,
)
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
from jupiter.core.common.sub.publish.testing.builders import (
    publish_entity,
    published_from_another_workspace,
)
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_published_entry_is_loaded_by_anyone(world: World) -> None:
    """With what hangs off it, but not its publishing."""
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)
    await dress_up(world, metric_entry_link(entry), location=False)
    published = await publish_entity(world, metric_entry_link(entry), activate=True)

    result = await world.execute(
        MetricEntryLoadPublicUseCase,
        MetricEntryLoadPublicArgs(external_id=published.external_id),
        as_user=AS_GUEST,
    )

    assert result.metric_entry.ref_id == entry.ref_id
    assert result.note is not None
    assert [str(contact.name) for contact in result.contacts] == ["Grace"]
    assert result.publish_entity is None


async def test_a_draft_is_not_loaded(world: World) -> None:
    """Only one that was made live."""
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)
    draft = await publish_entity(world, metric_entry_link(entry))

    with pytest.raises(InputValidationError, match="not active"):
        await world.execute(
            MetricEntryLoadPublicUseCase,
            MetricEntryLoadPublicArgs(external_id=draft.external_id),
            as_user=AS_GUEST,
        )


async def test_a_published_metric_is_not_an_entry(world: World) -> None:
    """Its entries are loaded through it instead."""
    metric = await a_metric(world)
    published = await publish_entity(world, metric_link(metric), activate=True)

    with pytest.raises(InputValidationError, match="does not refer to a metric entry"):
        await world.execute(
            MetricEntryLoadPublicUseCase,
            MetricEntryLoadPublicArgs(external_id=published.external_id),
            as_user=AS_GUEST,
        )


async def test_an_entry_of_an_archived_metric_is_not_loaded(world: World) -> None:
    """Archiving the metric takes its entries away from the public."""
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)
    published = await publish_entity(world, metric_entry_link(entry), activate=True)
    await world.execute(MetricArchiveUseCase, MetricArchiveArgs(ref_id=metric.ref_id))

    with pytest.raises((EntityNotFoundError, InputValidationError)):
        await world.execute(
            MetricEntryLoadPublicUseCase,
            MetricEntryLoadPublicArgs(external_id=published.external_id),
            as_user=AS_GUEST,
        )


async def test_one_published_from_another_workspace_is_not_loaded(
    world: World,
) -> None:
    """Whatever the publishing says, only the workspace's own is shown."""

    async def theirs(u: EntityId) -> EntityLink:
        metric = await a_metric(world, as_user=u)
        return metric_entry_link(await an_entry(world, metric.ref_id, as_user=u))

    published = await published_from_another_workspace(world, theirs)

    with pytest.raises(InputValidationError, match="does not refer to a workspace"):
        await world.execute(
            MetricEntryLoadPublicUseCase,
            MetricEntryLoadPublicArgs(external_id=published.external_id),
            as_user=AS_GUEST,
        )
