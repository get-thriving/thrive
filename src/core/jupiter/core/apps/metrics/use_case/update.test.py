"""Tests for updating a metric."""

from typing import Any

import pytest
from jupiter.core.apps.metrics.direction import MetricDirection
from jupiter.core.apps.metrics.name import MetricName
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.metrics.testing.builders import a_metric, metric_link
from jupiter.core.apps.metrics.use_case.update import (
    MetricUpdateArgs,
    MetricUpdateResult,
    MetricUpdateUseCase,
)
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


async def _update(
    world: World,
    ref_id: EntityId,
    *,
    use_case: type[MetricUpdateUseCase] = MetricUpdateUseCase,
    as_user: EntityId | None = None,
    **changes: Any,
) -> MetricUpdateResult:
    names = [
        "name",
        "is_key",
        "icon",
        "collection_period",
        "collection_eisen",
        "collection_difficulty",
        "collection_actionable_from_day",
        "collection_actionable_from_month",
        "collection_due_at_day",
        "collection_due_at_month",
        "metric_direction",
        "schedulability",
        "scheduling_event_duration_mins",
        "scheduling_event_count",
    ]
    fields: dict[str, Any] = {
        name: (
            UpdateAction.change_to(changes[name])
            if name in changes
            else UpdateAction.do_nothing()
        )
        for name in names
    }
    return await world.execute(
        use_case, MetricUpdateArgs(ref_id=ref_id, **fields), as_user=as_user
    )


async def _tasks(world: World, metric: Metric) -> list[InboxTask]:
    async with world.uow() as uow:
        return await uow.get_for(InboxTask).find_all_generic(
            allow_archived=True, owner=metric_link(metric)
        )


async def test_a_metric_is_renamed_and_turned_around(world: World) -> None:
    """Without collection it stays without."""
    metric = await a_metric(world)

    result = await _update(
        world,
        metric.ref_id,
        name=MetricName("Body weight"),
        is_key=True,
        metric_direction=MetricDirection.DOWN_IS_GOOD,
    )

    async with world.uow() as uow:
        stored = await uow.get_for(Metric).load_by_id(metric.ref_id)
    assert stored == result.updated_metric
    assert str(stored.name) == "Body weight"
    assert stored.is_key
    assert stored.metric_direction == MetricDirection.DOWN_IS_GOOD
    assert stored.collection_params is None
    assert not stored.is_sync_pending


async def test_a_change_elsewhere_keeps_how_to_collect(world: World) -> None:
    """Renaming does not reset the collection settings."""
    metric = await a_metric(
        world,
        collection_period=RecurringTaskPeriod.WEEKLY,
        collection_eisen=Eisen.IMPORTANT,
    )

    result = await _update(world, metric.ref_id, name=MetricName("Body weight"))

    assert result.updated_metric.collection_params == metric.collection_params


async def test_a_writer_updates_it_but_a_reader_cannot(world: World) -> None:
    """Changing needs writing."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    metric = await a_metric(world)
    await invite(world, metric_link(metric), bob, level=AccessLevel.READER)
    await invite(world, metric_link(metric), grace, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, metric.ref_id, as_user=bob, is_key=True)
    result = await _update(world, metric.ref_id, as_user=grace, is_key=True)
    assert result.updated_metric.is_key


async def test_a_change_to_how_to_collect_waits_for_a_sync(world: World) -> None:
    """Its tasks are left as they were, and it says so (ADR 0029)."""
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)
    (before,) = await _tasks(world, metric)

    result = await _update(
        world, metric.ref_id, collection_eisen=Eisen.IMPORTANT, is_key=True
    )

    assert result.updated_metric.is_sync_pending
    assert await _tasks(world, metric) == [before]


async def test_putting_it_back_is_in_sync_again(world: World) -> None:
    """Back to what its tasks were made from, nothing waits."""
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)

    await _update(world, metric.ref_id, name=MetricName("Body weight"))
    result = await _update(world, metric.ref_id, name=metric.name)

    assert not result.updated_metric.is_sync_pending


async def test_a_change_elsewhere_stays_in_sync(world: World) -> None:
    """Its tasks do not copy its direction or icon."""
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)

    result = await _update(
        world, metric.ref_id, metric_direction=MetricDirection.DOWN_IS_GOOD
    )

    assert not result.updated_metric.is_sync_pending
