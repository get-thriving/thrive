"""Tests for something removed leaving the initiatives it is in."""

from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.initiatives.sub.measure.target.metric import (
    InitiativeMetricTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.side import InitiativeTargetSide
from jupiter.core.apps.initiatives.sub.measure.use_case.archive import (
    InitiativeMeasureArchiveArgs,
    InitiativeMeasureArchiveUseCase,
)
from jupiter.core.apps.initiatives.testing.builders import an_initiative
from jupiter.core.apps.initiatives.testing.measures import a_measure, checkpoints
from jupiter.core.apps.metrics.sub.entry.use_case.remove import (
    MetricEntryRemoveArgs,
    MetricEntryRemoveUseCase,
)
from jupiter.core.apps.metrics.testing.builders import a_metric, an_entry, metric_link
from jupiter.core.apps.metrics.use_case.remove import (
    MetricRemoveArgs,
    MetricRemoveUseCase,
)
from jupiter.core.testing.world import World

_TARGET = InitiativeMetricTarget.new(
    InitiativeTargetSide.AT_LEAST, checkpoints((50, None))
)


async def _measures(world: World) -> list[InitiativeMeasure]:
    async with world.uow() as uow:
        return await uow.get_for(InitiativeMeasure).find_all_generic(
            allow_archived=True
        )


async def test_a_removed_metric_leaves_every_initiative(world: World) -> None:
    """Archived measures too, and the initiatives and other measures stay."""
    one, other = await an_initiative(world), await an_initiative(world)
    metric, kept_metric = await a_metric(world), await a_metric(world, "Steps")
    await a_measure(world, one, metric_link(metric), _TARGET)
    archived = await a_measure(world, other, metric_link(metric), _TARGET)
    kept = await a_measure(world, one, metric_link(kept_metric), _TARGET)
    await world.execute(
        InitiativeMeasureArchiveUseCase,
        InitiativeMeasureArchiveArgs(ref_id=archived.ref_id),
    )

    await world.execute(MetricRemoveUseCase, MetricRemoveArgs(ref_id=metric.ref_id))

    assert await _measures(world) == [kept]
    async with world.uow() as uow:
        await uow.get_for(Initiative).load_by_id(one.ref_id)
        await uow.get_for(Initiative).load_by_id(other.ref_id)


async def test_what_cannot_be_in_an_initiative_is_let_go(world: World) -> None:
    """Such as an entry with the ref id of something that is in one."""
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)
    measure = await a_measure(
        world, await an_initiative(world), metric_link(metric), _TARGET
    )
    assert entry.ref_id == metric.ref_id

    await world.execute(
        MetricEntryRemoveUseCase, MetricEntryRemoveArgs(ref_id=entry.ref_id)
    )

    assert await _measures(world) == [measure]
