"""Builders for metrics and their entries, in a `World`."""

from typing import Any

from jupiter.core.apps.metrics.direction import MetricDirection
from jupiter.core.apps.metrics.name import MetricName
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.metrics.sub.entry.root import MetricEntry
from jupiter.core.apps.metrics.sub.entry.use_case.create import (
    MetricEntryCreateArgs,
    MetricEntryCreateUseCase,
)
from jupiter.core.apps.metrics.use_case.create import (
    MetricCreateArgs,
    MetricCreateUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


def metric_create_args(name: str = "Weight", **overrides: Any) -> MetricCreateArgs:
    """What the WebUI sends for a new metric: no collection, unless asked for."""
    fields: dict[str, Any] = {
        "name": MetricName(name),
        "is_key": False,
        "icon": None,
        "collection_period": None,
        "collection_eisen": None,
        "collection_difficulty": None,
        "collection_actionable_from_day": None,
        "collection_actionable_from_month": None,
        "collection_due_at_day": None,
        "collection_due_at_month": None,
        "metric_unit": None,
        "metric_direction": MetricDirection.NONE,
        "schedulability": None,
        "scheduling_event_duration_mins": None,
        "scheduling_event_count": None,
    }
    fields.update(overrides)
    return MetricCreateArgs(**fields)


async def a_metric(
    world: World,
    name: str = "Weight",
    *,
    as_user: EntityId | None = None,
    **overrides: Any,
) -> Metric:
    """A new metric of a user."""
    result = await world.execute(
        MetricCreateUseCase, metric_create_args(name, **overrides), as_user=as_user
    )
    return result.new_metric


async def an_entry(
    world: World,
    metric_ref_id: EntityId,
    value: float = 70.5,
    collection_time: str | None = "2026-06-14",
    *,
    as_user: EntityId | None = None,
) -> MetricEntry:
    """A new entry of a metric, on a given day or today."""
    result = await world.execute(
        MetricEntryCreateUseCase,
        MetricEntryCreateArgs(
            metric_ref_id=metric_ref_id,
            value=value,
            collection_time=(
                ADate.from_str(collection_time) if collection_time else None
            ),
        ),
        as_user=as_user,
    )
    return result.new_metric_entry


def metric_link(metric: Metric) -> EntityLink:
    """The link to a metric, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.METRIC.value, metric.ref_id)


def metric_entry_link(entry: MetricEntry) -> EntityLink:
    """The link to a metric entry, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.METRIC_ENTRY.value, entry.ref_id)


async def a_dressed_up_metric(world: World) -> tuple[Metric, MetricEntry]:
    """A published metric with a published entry, and all that can hang off both."""
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)
    await dress_up(
        world, metric_link(metric), contact=False, location=False, publish=True
    )
    await dress_up(world, metric_entry_link(entry), location=False, publish=True)
    return metric, entry
