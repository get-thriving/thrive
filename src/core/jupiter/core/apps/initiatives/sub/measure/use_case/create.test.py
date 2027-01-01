"""Tests for putting something in an initiative."""

import pytest
from jupiter.core.apps.big_plans.testing.builders import a_big_plan, big_plan_link
from jupiter.core.apps.habits.testing.builders import a_habit, habit_link
from jupiter.core.apps.initiatives.sub.measure.role import InitiativeMeasureRole
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.initiatives.sub.measure.target.big_plan import (
    InitiativeBigPlanTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.metric import (
    InitiativeMetricTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.share import InitiativeShareTarget
from jupiter.core.apps.initiatives.sub.measure.target.side import InitiativeTargetSide
from jupiter.core.apps.initiatives.sub.measure.use_case.archive import (
    InitiativeMeasureArchiveArgs,
    InitiativeMeasureArchiveUseCase,
)
from jupiter.core.apps.initiatives.testing.builders import an_initiative
from jupiter.core.apps.initiatives.testing.measures import a_measure, checkpoints
from jupiter.core.apps.metrics.testing.builders import a_metric, metric_link
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError

_WEIGHT = InitiativeMetricTarget.new(
    InitiativeTargetSide.AT_MOST,
    checkpoints((90, "2027-03-01"), (87, "2027-06-01"), (85, "2027-09-01")),
)


async def test_a_metric_is_an_outcome_and_a_habit_an_effort(world: World) -> None:
    """Unless the user says otherwise."""
    initiative = await an_initiative(world)
    metric, habit = await a_metric(world), await a_habit(world)
    other_habit = await a_habit(world, "Run")
    often = InitiativeShareTarget.new(checkpoints((50, "2027-03-01"), (75, None)))

    outcome = await a_measure(world, initiative, metric_link(metric), _WEIGHT)
    effort = await a_measure(world, initiative, habit_link(habit), often)
    other = await a_measure(
        world,
        initiative,
        habit_link(other_habit),
        often,
        InitiativeMeasureRole.OUTCOME,
    )

    assert outcome.role is InitiativeMeasureRole.OUTCOME
    assert effort.role is InitiativeMeasureRole.EFFORT
    assert other.role is InitiativeMeasureRole.OUTCOME
    async with world.uow() as uow:
        stored = await uow.get_for(InitiativeMeasure).find_all_generic(
            parent_ref_id=initiative.ref_id
        )
    assert sorted(stored, key=lambda m: m.ref_id.as_int()) == [outcome, effort, other]


async def test_something_is_in_an_initiative_once(world: World) -> None:
    """But it can be in others, and be put back after it was archived."""
    initiative, metric = await an_initiative(world), await a_metric(world)
    first = await a_measure(world, initiative, metric_link(metric), _WEIGHT)
    await a_measure(world, await an_initiative(world), metric_link(metric), _WEIGHT)

    with pytest.raises(InputValidationError, match="Weight is already in"):
        await a_measure(world, initiative, metric_link(metric), _WEIGHT)
    await world.execute(
        InitiativeMeasureArchiveUseCase,
        InitiativeMeasureArchiveArgs(ref_id=first.ref_id),
    )
    again = await a_measure(world, initiative, metric_link(metric), _WEIGHT)

    assert again.ref_id != first.ref_id


async def test_the_dates_are_inside_the_initiative(world: World) -> None:
    """And the target is one for its kind."""
    initiative, big_plan = await an_initiative(world), await a_big_plan(world)

    with pytest.raises(InputValidationError, match="2026-12-31 should be in"):
        await a_measure(
            world,
            initiative,
            big_plan_link(big_plan),
            InitiativeBigPlanTarget.new(ADate.from_str("2026-12-31")),
        )
    with pytest.raises(InputValidationError, match="does not take a metric target"):
        await a_measure(world, initiative, big_plan_link(big_plan), _WEIGHT)


async def test_a_user_needs_to_write_the_initiative_and_read_the_rest(
    world: World,
) -> None:
    """As the initiative only looks at what is in it."""
    bob = await another_user(world)
    initiative, metric = await an_initiative(world), await a_metric(world)

    await invite(world, metric_link(metric), bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await a_measure(world, initiative, metric_link(metric), _WEIGHT, as_user=bob)

    own = await an_initiative(world, as_user=bob)
    await a_measure(world, own, metric_link(metric), _WEIGHT, as_user=bob)
    hidden = await a_metric(world, "Steps")
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await a_measure(world, own, metric_link(hidden), _WEIGHT, as_user=bob)


@pytest.mark.parametrize(
    "feature", [WorkspaceFeature.INITIATIVES, WorkspaceFeature.METRICS]
)
async def test_it_needs_both_features(world: World, feature: WorkspaceFeature) -> None:
    """Initiatives, and what is put in one."""
    initiative, metric = await an_initiative(world), await a_metric(world)
    await world.set_workspace_feature(feature, False)

    with pytest.raises(UnavailableForContextError):
        await a_measure(world, initiative, metric_link(metric), _WEIGHT)
