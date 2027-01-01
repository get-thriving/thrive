"""Tests for changing an outcome or an effort."""

from typing import Any

import pytest
from jupiter.core.apps.initiatives.sub.measure.role import InitiativeMeasureRole
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.initiatives.sub.measure.target.metric import (
    InitiativeMetricTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.side import InitiativeTargetSide
from jupiter.core.apps.initiatives.sub.measure.use_case.update import (
    InitiativeMeasureUpdateArgs,
    InitiativeMeasureUpdateUseCase,
)
from jupiter.core.apps.initiatives.testing.builders import an_initiative
from jupiter.core.apps.initiatives.testing.measures import a_measure, checkpoints
from jupiter.core.apps.metrics.testing.builders import a_metric, metric_link
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError


def _weight(value: float, date: str | None) -> InitiativeMetricTarget:
    return InitiativeMetricTarget.new(
        InitiativeTargetSide.AT_MOST, checkpoints((value, date))
    )


async def _a_measure(world: World) -> InitiativeMeasure:
    metric = await a_metric(world)
    return await a_measure(
        world, await an_initiative(world), metric_link(metric), _weight(85, None)
    )


async def _change(
    world: World,
    measure: InitiativeMeasure,
    *,
    as_user: EntityId | None = None,
    **changes: Any,
) -> InitiativeMeasure:
    fields: dict[str, UpdateAction[Any]] = {
        "role": UpdateAction.do_nothing(),
        "target": UpdateAction.do_nothing(),
    }
    fields.update({f: UpdateAction.change_to(value) for f, value in changes.items()})
    result = await world.execute(
        InitiativeMeasureUpdateUseCase,
        InitiativeMeasureUpdateArgs(ref_id=measure.ref_id, **fields),
        as_user=as_user,
    )
    return result.updated_measure


async def test_the_role_and_the_target_change(world: World) -> None:
    """Each on its own, and they are stored."""
    measure = await _a_measure(world)

    moved = await _change(world, measure, role=InitiativeMeasureRole.EFFORT)
    lighter = await _change(world, measure, target=_weight(80, "2027-09-01"))

    assert (moved.role, moved.target) == (InitiativeMeasureRole.EFFORT, measure.target)
    assert lighter.role is InitiativeMeasureRole.EFFORT
    assert lighter.target == _weight(80, "2027-09-01")
    async with world.uow() as uow:
        stored = await uow.get_for(InitiativeMeasure).load_by_id(measure.ref_id)
    assert stored == lighter


async def test_the_dates_stay_inside_the_initiative(world: World) -> None:
    """Or nothing changes."""
    measure = await _a_measure(world)

    with pytest.raises(InputValidationError, match="2028-01-01 should be in"):
        await _change(world, measure, target=_weight(80, "2028-01-01"))


async def test_only_who_can_write_the_initiative_can(world: World) -> None:
    """Whatever they can do with the metric."""
    bob = await another_user(world)
    measure = await _a_measure(world)
    await invite(world, measure.subject, bob, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _change(world, measure, as_user=bob, role=InitiativeMeasureRole.EFFORT)


async def test_it_needs_initiatives(world: World) -> None:
    """Which can be turned off later."""
    measure = await _a_measure(world)
    await world.set_workspace_feature(WorkspaceFeature.INITIATIVES, False)

    with pytest.raises(UnavailableForContextError):
        await _change(world, measure, role=InitiativeMeasureRole.EFFORT)
