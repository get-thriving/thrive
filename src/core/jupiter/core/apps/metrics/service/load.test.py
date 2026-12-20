"""Tests for loading a metric with what hangs off it."""

import pytest
from jupiter.core.apps.metrics.service.load import MetricLoadService
from jupiter.core.apps.metrics.sub.entry.use_case.archive import (
    MetricEntryArchiveArgs,
    MetricEntryArchiveUseCase,
)
from jupiter.core.apps.metrics.testing.builders import (
    a_metric,
    an_entry,
    metric_entry_link,
    metric_link,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError


async def test_a_bare_metric_is_loaded(world: World) -> None:
    """With nothing hanging off it, nor an access status when no one asks."""
    metric = await a_metric(world)

    async with world.uow() as uow:
        result = await MetricLoadService().do_it(uow, world.workspace_ref_id, metric)

    assert result.metric == metric
    assert (result.tags, result.metric_entries, result.metric_entry_tags) == (
        [],
        [],
        [],
    )
    assert result.metric_entry_contacts is None
    assert result.collection_tasks == []
    assert result.collection_tasks_total_cnt == 0
    assert result.note is None
    assert result.publish_entity is None
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is None


async def test_a_metric_is_loaded_with_what_hangs_off_it(world: World) -> None:
    """Its tags, note, publishing, entries, collection tasks and the asker's access."""
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)
    entry = await an_entry(world, metric.ref_id)
    await dress_up(world, metric_link(metric), contact=False, location=False)
    published = await publish_entity(world, metric_link(metric))

    async with world.uow() as uow:
        result = await MetricLoadService().do_it(
            uow, world.workspace_ref_id, metric, user_ref_id=world.user_ref_id
        )
        bare = await MetricLoadService().do_it(
            uow,
            world.workspace_ref_id,
            metric,
            include_collection_tasks=False,
            include_publish_entity=False,
        )

    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert result.note is not None
    assert result.publish_entity is not None
    assert result.publish_entity.ref_id == published.ref_id
    assert [it.ref_id for it in result.metric_entries] == [entry.ref_id]
    assert len(result.collection_tasks) == 1
    assert result.collection_tasks_total_cnt == 1
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER
    assert bare.collection_tasks == []
    assert bare.collection_tasks_total_cnt == 0
    assert bare.publish_entity is None


async def test_the_entries_tags_always_come_and_their_contacts_when_asked_for(
    world: World,
) -> None:
    """For each entry, an empty list for those with none."""
    metric = await a_metric(world)
    dressed = await an_entry(world, metric.ref_id, 70.0)
    bare = await an_entry(world, metric.ref_id, 71.0)
    await dress_up(world, metric_entry_link(dressed), location=False)

    async with world.uow() as uow:
        plain = await MetricLoadService().do_it(uow, world.workspace_ref_id, metric)
        full = await MetricLoadService().do_it(
            uow,
            world.workspace_ref_id,
            metric,
            include_entry_tags_and_contacts=True,
        )

    for result in (plain, full):
        tags = {it.metric_entry_ref_id: it.tags for it in result.metric_entry_tags}
        assert [str(tag.name) for tag in tags[dressed.ref_id]] == ["home"]
        assert tags[bare.ref_id] == []
    assert plain.metric_entry_contacts is None
    assert full.metric_entry_contacts is not None
    assert [str(c.name) for c in full.metric_entry_contacts[dressed.ref_id]] == [
        "Grace"
    ]
    assert bare.ref_id not in full.metric_entry_contacts


async def test_archived_entries_come_only_when_asked_for(world: World) -> None:
    """Otherwise only the live ones."""
    metric = await a_metric(world)
    gone = await an_entry(world, metric.ref_id, 70.0)
    kept = await an_entry(world, metric.ref_id, 71.0)
    await world.execute(
        MetricEntryArchiveUseCase, MetricEntryArchiveArgs(ref_id=gone.ref_id)
    )

    async with world.uow() as uow:
        live = await MetricLoadService().do_it(
            uow, world.workspace_ref_id, metric, user_ref_id=world.user_ref_id
        )
        every = await MetricLoadService().do_it(
            uow,
            world.workspace_ref_id,
            metric,
            user_ref_id=world.user_ref_id,
            allow_archived_entries=True,
        )

    assert [it.ref_id for it in live.metric_entries] == [kept.ref_id]
    assert {it.ref_id for it in every.metric_entries} == {gone.ref_id, kept.ref_id}


async def test_collection_tasks_are_paged_from_an_offset(world: World) -> None:
    """Past the end there are none, and a negative offset is refused."""
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)

    async with world.uow() as uow:
        past = await MetricLoadService().do_it(
            uow, world.workspace_ref_id, metric, collection_task_retrieve_offset=1
        )
        with pytest.raises(InputValidationError):
            await MetricLoadService().do_it(
                uow, world.workspace_ref_id, metric, collection_task_retrieve_offset=-1
            )

    assert past.collection_tasks == []
    assert past.collection_tasks_total_cnt == 1
