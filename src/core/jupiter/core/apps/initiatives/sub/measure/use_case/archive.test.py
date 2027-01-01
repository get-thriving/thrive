"""Tests for archiving an outcome or an effort."""

import pytest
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
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.metrics.testing.builders import a_metric, metric_link
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _a_measure(world: World) -> InitiativeMeasure:
    return await a_measure(
        world,
        await an_initiative(world),
        metric_link(await a_metric(world)),
        InitiativeMetricTarget.new(
            InitiativeTargetSide.AT_LEAST, checkpoints((50, None))
        ),
    )


async def _archive(
    world: World, measure: InitiativeMeasure, as_user: EntityId | None = None
) -> None:
    await world.execute(
        InitiativeMeasureArchiveUseCase,
        InitiativeMeasureArchiveArgs(ref_id=measure.ref_id),
        as_user=as_user,
    )


async def test_it_is_archived_and_the_metric_stays(world: World) -> None:
    """As does the initiative."""
    measure = await _a_measure(world)

    await _archive(world, measure)

    async with world.uow() as uow:
        stored = await uow.get_for(InitiativeMeasure).load_by_id(
            measure.ref_id, allow_archived=True
        )
        stored_metric = await uow.get_for(Metric).load_by_id(measure.subject.ref_id)
    assert stored.archived
    assert not stored_metric.archived


async def test_only_who_can_write_the_initiative_can(world: World) -> None:
    """Anybody else cannot even see it."""
    bob = await another_user(world)
    measure = await _a_measure(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _archive(world, measure, as_user=bob)
