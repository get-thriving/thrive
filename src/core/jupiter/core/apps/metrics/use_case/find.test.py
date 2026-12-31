"""Tests for finding metrics."""

from typing import Any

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
from jupiter.core.apps.metrics.use_case.archive import (
    MetricArchiveArgs,
    MetricArchiveUseCase,
)
from jupiter.core.apps.metrics.use_case.find import (
    MetricFindArgs,
    MetricFindResult,
    MetricFindUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _find(
    world: World, *, as_user: EntityId | None = None, **overrides: Any
) -> MetricFindResult:
    fields: dict[str, Any] = {
        "allow_archived": None,
        "include_notes": None,
        "include_entries": None,
        "include_collection_inbox_tasks": None,
        "include_metric_entry_notes": None,
        "include_tags": None,
        "filter_ref_ids": None,
        "filter_entry_ref_ids": None,
    }
    fields.update(overrides)
    return await world.execute(
        MetricFindUseCase, MetricFindArgs(**fields), as_user=as_user
    )


def _names(result: MetricFindResult) -> list[str]:
    return sorted(str(entry.metric.name) for entry in result.entries)


async def test_nothing_is_found_when_there_are_no_metrics(world: World) -> None:
    """An empty list."""
    assert (await _find(world)).entries == []


async def test_only_the_metrics_are_found_by_default(world: World) -> None:
    """With their owner and access, but nothing else."""
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)
    await an_entry(world, metric.ref_id)
    await dress_up(world, metric_link(metric), contact=False, location=False)

    (entry,) = (await _find(world)).entries

    assert entry.metric == metric
    assert entry.tags == []
    assert entry.note is None
    assert entry.metric_entries is None
    assert entry.metric_collection_inbox_tasks is None
    assert entry.metric_entry_notes is None
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.access_level == AccessLevel.OWNER


async def test_what_hangs_off_them_comes_when_asked_for(world: World) -> None:
    """Each metric with its own entries, tasks, notes and tags; empty, not missing."""
    weight = await a_metric(
        world, "Weight", collection_period=RecurringTaskPeriod.DAILY
    )
    await a_metric(world, "Steps")
    entry = await an_entry(world, weight.ref_id)
    await dress_up(world, metric_link(weight), contact=False, location=False)
    await dress_up(world, metric_entry_link(entry), location=False)

    result = await _find(
        world,
        include_notes=True,
        include_entries=True,
        include_collection_inbox_tasks=True,
        include_metric_entry_notes=True,
        include_tags=True,
    )

    by_name = {str(it.metric.name): it for it in result.entries}
    weight_entry = by_name["Weight"]
    assert weight_entry.metric_entries is not None
    assert [it.ref_id for it in weight_entry.metric_entries] == [entry.ref_id]
    assert weight_entry.metric_collection_inbox_tasks is not None
    assert len(weight_entry.metric_collection_inbox_tasks) == 1
    assert weight_entry.metric_entry_notes is not None
    assert len(weight_entry.metric_entry_notes) == 1
    assert [str(tag.name) for tag in weight_entry.tags] == ["home"]
    assert weight_entry.note is not None
    steps = by_name["Steps"]
    assert steps.metric_entries == []
    assert steps.metric_collection_inbox_tasks == []
    assert steps.metric_entry_notes == []
    assert steps.tags == []


async def test_asked_for_entries_are_a_list_even_when_there_are_none(
    world: World,
) -> None:
    """Empty, not missing, whatever the other metrics have."""
    await a_metric(world)

    (entry,) = (
        await _find(world, include_entries=True, include_collection_inbox_tasks=True)
    ).entries

    assert entry.metric_entries == []
    assert entry.metric_collection_inbox_tasks == []


async def test_entries_are_found_by_id_and_archived_ones_when_asked_for(
    world: World,
) -> None:
    """Archived entries come with archived metrics."""
    metric = await a_metric(world)
    first = await an_entry(world, metric.ref_id, 70.0)
    gone = await an_entry(world, metric.ref_id, 71.0)
    await world.execute(
        MetricEntryArchiveUseCase, MetricEntryArchiveArgs(ref_id=gone.ref_id)
    )

    def entries(result: MetricFindResult) -> set[EntityId]:
        (found,) = result.entries
        assert found.metric_entries is not None
        return {it.ref_id for it in found.metric_entries}

    assert entries(await _find(world, include_entries=True)) == {first.ref_id}
    assert entries(await _find(world, include_entries=True, allow_archived=True)) == {
        first.ref_id,
        gone.ref_id,
    }
    assert (
        entries(
            await _find(world, include_entries=True, filter_entry_ref_ids=[gone.ref_id])
        )
        == set()
    )


async def test_archived_metrics_are_found_only_when_asked_for(world: World) -> None:
    """And by id."""
    gone = await a_metric(world, "Gone")
    kept = await a_metric(world, "Kept")
    await world.execute(MetricArchiveUseCase, MetricArchiveArgs(ref_id=gone.ref_id))

    assert _names(await _find(world)) == ["Kept"]
    assert _names(await _find(world, allow_archived=True)) == ["Gone", "Kept"]
    assert _names(await _find(world, filter_ref_ids=[kept.ref_id])) == ["Kept"]


async def test_another_users_metrics_are_found_once_shared(world: World) -> None:
    """With their entries, which the sharing reaches too."""
    bob = await another_user(world)
    metric = await a_metric(world)
    await an_entry(world, metric.ref_id)

    assert (await _find(world, as_user=bob)).entries == []

    await invite(world, metric_link(metric), bob)

    (entry,) = (await _find(world, as_user=bob, include_entries=True)).entries
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.access_level == AccessLevel.READER
    assert entry.metric_entries is not None
    assert len(entry.metric_entries) == 1
