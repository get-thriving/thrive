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
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    inbox_task_collection_ref_id,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


async def _update(
    world: World,
    ref_id: EntityId,
    *,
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
        MetricUpdateUseCase, MetricUpdateArgs(ref_id=ref_id, **fields), as_user=as_user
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
    assert result.updated_inbox_tasks == []


async def test_starting_to_collect_makes_a_collection_task(world: World) -> None:
    """Regular and easy unless told otherwise."""
    metric = await a_metric(world)

    result = await _update(
        world, metric.ref_id, collection_period=RecurringTaskPeriod.DAILY
    )

    params = result.updated_metric.collection_params
    assert params is not None
    assert params.period == RecurringTaskPeriod.DAILY
    assert (params.eisen, params.difficulty) == (Eisen.REGULAR, Difficulty.EASY)
    assert len(await _tasks(world, metric)) == 1


async def test_changing_how_to_collect_changes_the_collection_tasks(
    world: World,
) -> None:
    """Each one takes on the new settings; the period stays."""
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)

    result = await _update(
        world,
        metric.ref_id,
        collection_eisen=Eisen.IMPORTANT,
        collection_difficulty=Difficulty.HARD,
    )

    params = result.updated_metric.collection_params
    assert params is not None
    assert params.period == RecurringTaskPeriod.DAILY
    assert (params.eisen, params.difficulty) == (Eisen.IMPORTANT, Difficulty.HARD)
    (task,) = result.updated_inbox_tasks
    assert (task.eisen, task.difficulty) == (Eisen.IMPORTANT, Difficulty.HARD)


async def test_a_change_elsewhere_keeps_how_to_collect(world: World) -> None:
    """Renaming does not reset the collection settings."""
    metric = await a_metric(
        world,
        collection_period=RecurringTaskPeriod.WEEKLY,
        collection_eisen=Eisen.IMPORTANT,
    )

    result = await _update(world, metric.ref_id, name=MetricName("Body weight"))

    assert result.updated_metric.collection_params == metric.collection_params


async def test_stopping_collection_archives_the_collection_tasks(
    world: World,
) -> None:
    """None are made again."""
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)

    result = await _update(world, metric.ref_id, collection_period=None)

    assert result.updated_metric.collection_params is None
    assert [task.archived for task in await _tasks(world, metric)] == [True]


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


async def test_a_writer_starting_collection_makes_the_task_for_the_owner(
    world: World,
) -> None:
    """In the owner's workspace, where the metric is."""
    bob = await another_user(world)
    metric = await a_metric(world)
    await invite(world, metric_link(metric), bob, level=AccessLevel.WRITER)

    await _update(
        world, metric.ref_id, as_user=bob, collection_period=RecurringTaskPeriod.DAILY
    )

    (task,) = await _tasks(world, metric)
    assert task.inbox_task_collection.ref_id == await inbox_task_collection_ref_id(
        world
    )
