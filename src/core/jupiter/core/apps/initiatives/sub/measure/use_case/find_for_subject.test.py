"""Tests for finding the initiatives something is in."""

from jupiter.core.apps.habits.testing.builders import a_habit, habit_link
from jupiter.core.apps.initiatives.sub.measure.target.metric import (
    InitiativeMetricTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.share import InitiativeShareTarget
from jupiter.core.apps.initiatives.sub.measure.target.side import InitiativeTargetSide
from jupiter.core.apps.initiatives.sub.measure.use_case.archive import (
    InitiativeMeasureArchiveArgs,
    InitiativeMeasureArchiveUseCase,
)
from jupiter.core.apps.initiatives.sub.measure.use_case.find_for_subject import (
    InitiativeMeasureFindForSubjectArgs,
    InitiativeMeasureFindForSubjectResultEntry,
    InitiativeMeasureFindForSubjectUseCase,
)
from jupiter.core.apps.initiatives.testing.builders import an_initiative
from jupiter.core.apps.initiatives.testing.measures import a_measure, checkpoints
from jupiter.core.apps.initiatives.use_case.archive import (
    InitiativeArchiveArgs,
    InitiativeArchiveUseCase,
)
from jupiter.core.apps.metrics.testing.builders import a_metric, metric_link
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink

_LIGHT = InitiativeMetricTarget.new(
    InitiativeTargetSide.AT_MOST, checkpoints((85, None))
)
_OFTEN = InitiativeShareTarget.new(checkpoints((75, None)))


async def _found(
    world: World, subject: EntityLink, as_user: EntityId | None = None
) -> list[InitiativeMeasureFindForSubjectResultEntry]:
    result = await world.execute(
        InitiativeMeasureFindForSubjectUseCase,
        InitiativeMeasureFindForSubjectArgs(subject=subject),
        as_user=as_user,
    )
    return result.entries


async def test_every_initiative_it_is_in_is_found(world: World) -> None:
    """With its own target there, and how it is going, and nothing of the others."""
    metric, habit = await a_metric(world), await a_habit(world)
    health = await an_initiative(world, "Health")
    sofa = await an_initiative(world, "Get off the sofa")
    await an_initiative(world, "Read the plays")
    in_health = await a_measure(world, health, metric_link(metric), _LIGHT)
    in_sofa = await a_measure(world, sofa, metric_link(metric), _LIGHT)
    await a_measure(world, health, habit_link(habit), _OFTEN)

    entries = await _found(world, metric_link(metric))

    assert sorted(
        ((it.initiative, it.measure.measure) for it in entries),
        key=lambda it: it[1].ref_id.as_int(),
    ) == [(health, in_health), (sofa, in_sofa)]
    assert all(it.measure.metric == metric for it in entries)
    assert all(it.measure.progress is not None for it in entries)


async def test_something_in_no_initiative_has_none(world: World) -> None:
    """Which is most things."""
    assert await _found(world, metric_link(await a_metric(world))) == []


async def test_what_is_archived_is_not_found(world: World) -> None:
    """Be it the target, or the whole initiative."""
    metric = await a_metric(world)
    gone = await an_initiative(world, "Gone")
    await a_measure(world, gone, metric_link(metric), _LIGHT)
    target = await a_measure(
        world, await an_initiative(world), metric_link(metric), _LIGHT
    )

    await world.execute(
        InitiativeArchiveUseCase, InitiativeArchiveArgs(ref_id=gone.ref_id)
    )
    await world.execute(
        InitiativeMeasureArchiveUseCase,
        InitiativeMeasureArchiveArgs(ref_id=target.ref_id),
    )

    assert await _found(world, metric_link(metric)) == []


async def test_only_what_the_user_can_read_is_found(world: World) -> None:
    """Sharing a metric does not tell of the initiatives others have it in."""
    bob = await another_user(world)
    metric = await a_metric(world)
    mine = await an_initiative(world, "Mine")
    await a_measure(world, mine, metric_link(metric), _LIGHT)
    await invite(world, metric_link(metric), bob)

    assert await _found(world, metric_link(metric), as_user=bob) == []

    bobs = await an_initiative(world, "Bob's", as_user=bob)
    await a_measure(world, bobs, metric_link(metric), _LIGHT, as_user=bob)

    for user, initiative in ((bob, bobs), (world.user_ref_id, mine)):
        entries = await _found(world, metric_link(metric), as_user=user)
        assert [it.initiative for it in entries] == [initiative]
