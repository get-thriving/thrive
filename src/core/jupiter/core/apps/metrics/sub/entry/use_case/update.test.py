"""Tests for updating a metric entry."""

import pytest
from jupiter.core.apps.metrics.sub.entry.root import MetricEntry
from jupiter.core.apps.metrics.sub.entry.use_case.update import (
    MetricEntryUpdateArgs,
    MetricEntryUpdateUseCase,
)
from jupiter.core.apps.metrics.testing.builders import a_metric, an_entry, metric_link
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def _set_value(ref_id: EntityId, value: float) -> MetricEntryUpdateArgs:
    return MetricEntryUpdateArgs(
        ref_id=ref_id,
        collection_time=UpdateAction.do_nothing(),
        value=UpdateAction.change_to(value),
    )


async def test_an_entry_is_moved_and_corrected(world: World) -> None:
    """And renamed after what it now is."""
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id, 70.5, "2026-06-01")

    result = await world.execute(
        MetricEntryUpdateUseCase,
        MetricEntryUpdateArgs(
            ref_id=entry.ref_id,
            collection_time=UpdateAction.change_to(ADate.from_str("2026-06-02")),
            value=UpdateAction.change_to(69.0),
        ),
    )

    async with world.uow() as uow:
        stored = await uow.get_for(MetricEntry).load_by_id(entry.ref_id)
    assert stored == result.updated_metric_entry
    assert stored.collection_time == ADate.from_str("2026-06-02")
    assert stored.value == 69.0
    assert str(stored.name) == "Entry for 2026-06-02 value=69.0"


async def test_a_writer_of_the_metric_corrects_it_but_a_reader_cannot(
    world: World,
) -> None:
    """The metric's sharing reaches its entries."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)
    await invite(world, metric_link(metric), bob, level=AccessLevel.READER)
    await invite(world, metric_link(metric), grace, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            MetricEntryUpdateUseCase, _set_value(entry.ref_id, 1.0), as_user=bob
        )
    result = await world.execute(
        MetricEntryUpdateUseCase, _set_value(entry.ref_id, 1.0), as_user=grace
    )
    assert result.updated_metric_entry.value == 1.0
