"""Tests for loading what the outcomes and efforts are of."""

from jupiter.core.apps.initiatives.initiative_date import InitiativeDate
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.initiatives.sub.measure.service.load_subjects import (
    INITIATIVE_SUBJECT_TYPES,
    LoadInitiativeSubjectsService,
)
from jupiter.core.apps.initiatives.sub.measure.subject import INITIATIVE_SUBJECT_KINDS
from jupiter.core.apps.initiatives.sub.measure.target.metric import (
    InitiativeMetricTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.side import InitiativeTargetSide
from jupiter.core.apps.initiatives.sub.measure.target.smart_list import (
    InitiativeSmartListTarget,
)
from jupiter.core.apps.initiatives.testing.builders import an_initiative
from jupiter.core.apps.initiatives.testing.measures import a_measure, checkpoints
from jupiter.core.apps.metrics.testing.builders import a_metric, metric_link
from jupiter.core.apps.metrics.use_case.archive import (
    MetricArchiveArgs,
    MetricArchiveUseCase,
)
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    smart_list_link,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink

_AT_THE_END = checkpoints((50, None))


def test_every_kind_can_be_loaded() -> None:
    """Under the name of its class, which the removal hook goes by too."""
    assert set(INITIATIVE_SUBJECT_TYPES) == set(INITIATIVE_SUBJECT_KINDS)
    for tag, entity_type in INITIATIVE_SUBJECT_TYPES.items():
        assert entity_type.__name__ == tag


async def _loaded(
    world: World, user_ref_id: EntityId, measures: list[InitiativeMeasure]
) -> set[EntityLink]:
    async with world.uow() as uow:
        return set(
            await LoadInitiativeSubjectsService().do_it(uow, user_ref_id, measures)
        )


async def test_only_what_the_user_can_see_is_loaded(world: World) -> None:
    """Archived ones too."""
    bob = await another_user(world)
    metric, smart_list = await a_metric(world), await a_smart_list(world)
    initiative = await an_initiative(
        world, start_date=InitiativeDate("2026-01"), end_date=InitiativeDate("2026-12")
    )
    measures = [
        await a_measure(
            world,
            initiative,
            metric_link(metric),
            InitiativeMetricTarget.new(InitiativeTargetSide.AT_LEAST, _AT_THE_END),
        ),
        await a_measure(
            world,
            initiative,
            smart_list_link(smart_list),
            InitiativeSmartListTarget.new(_AT_THE_END),
        ),
    ]
    await invite(world, smart_list_link(smart_list), bob)
    await world.execute(MetricArchiveUseCase, MetricArchiveArgs(ref_id=metric.ref_id))

    links = {metric_link(metric), smart_list_link(smart_list)}
    assert await _loaded(world, world.user_ref_id, measures) == links
    assert await _loaded(world, bob, measures) == {smart_list_link(smart_list)}
    assert await _loaded(world, bob, measures[:1]) == set()
    assert await _loaded(world, world.user_ref_id, []) == set()
