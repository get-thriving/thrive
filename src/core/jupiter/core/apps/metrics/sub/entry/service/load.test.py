"""Tests for loading a metric entry with what hangs off it."""

import pytest
from jupiter.core.apps.metrics.sub.entry.service.load import MetricEntryLoadService
from jupiter.core.apps.metrics.sub.entry.use_case.archive import (
    MetricEntryArchiveArgs,
    MetricEntryArchiveUseCase,
)
from jupiter.core.apps.metrics.testing.builders import (
    a_metric,
    an_entry,
    metric_entry_link,
)
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_bare_entry_is_loaded(world: World) -> None:
    """With nothing hanging off it."""
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)

    async with world.uow() as uow:
        result = await MetricEntryLoadService().do_it(
            uow, world.workspace_ref_id, entry.ref_id
        )

    assert result.metric_entry == entry
    assert (result.tags, result.contacts) == ([], [])
    assert result.note is None
    assert result.publish_entity is None


async def test_an_entry_is_loaded_with_what_hangs_off_it(world: World) -> None:
    """Tags, contacts, its note and its publishing, when asked for."""
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)
    await dress_up(world, metric_entry_link(entry), location=False)
    published = await publish_entity(world, metric_entry_link(entry))

    async with world.uow() as uow:
        result = await MetricEntryLoadService().do_it(
            uow, world.workspace_ref_id, entry.ref_id
        )
        unpublished = await MetricEntryLoadService().do_it(
            uow, world.workspace_ref_id, entry.ref_id, include_publish_entity=False
        )

    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert [str(contact.name) for contact in result.contacts] == ["Grace"]
    assert result.note is not None
    assert result.publish_entity is not None
    assert result.publish_entity.ref_id == published.ref_id
    assert unpublished.publish_entity is None


async def test_an_archived_entry_is_loaded_only_when_asked_for(world: World) -> None:
    """Otherwise it is not found."""
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)
    await world.execute(
        MetricEntryArchiveUseCase, MetricEntryArchiveArgs(ref_id=entry.ref_id)
    )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await MetricEntryLoadService().do_it(
                uow, world.workspace_ref_id, entry.ref_id
            )
        result = await MetricEntryLoadService().do_it(
            uow, world.workspace_ref_id, entry.ref_id, allow_archived=True
        )
    assert result.metric_entry.archived
