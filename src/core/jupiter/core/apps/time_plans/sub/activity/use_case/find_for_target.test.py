"""Tests for finding the time plan activities of a target."""

import pytest
from jupiter.core.apps.big_plans.testing.builders import a_big_plan, big_plan_link
from jupiter.core.apps.time_plans.sub.activity.use_case.archive import (
    TimePlanActivityArchiveArgs,
    TimePlanActivityArchiveUseCase,
)
from jupiter.core.apps.time_plans.sub.activity.use_case.find_for_target import (
    TimePlanActivityFindForTargetArgs,
    TimePlanActivityFindForTargetResult,
    TimePlanActivityFindForTargetUseCase,
)
from jupiter.core.apps.time_plans.testing.builders import (
    a_time_plan,
    plan_big_plans,
    time_plan_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.use_case import UnavailableForContextError


async def _find(
    world: World,
    target: EntityLink,
    *,
    allow_archived: bool | None = None,
    as_user: EntityId | None = None,
) -> TimePlanActivityFindForTargetResult:
    return await world.execute(
        TimePlanActivityFindForTargetUseCase,
        TimePlanActivityFindForTargetArgs(allow_archived=allow_archived, target=target),
        as_user=as_user,
    )


async def test_the_activities_of_a_target_come_with_their_plans(
    world: World,
) -> None:
    """From every plan, archived ones only when asked; other targets left out."""
    this_week = await a_time_plan(world)
    next_week = await a_time_plan(world, right_now="2026-06-22")
    week_after = await a_time_plan(world, right_now="2026-06-29")
    big_plan = await a_big_plan(world, "Move house")
    other = await a_big_plan(world, "Learn Dutch")
    [first] = await plan_big_plans(world, this_week, big_plan.ref_id)
    [second] = await plan_big_plans(world, next_week, big_plan.ref_id)
    [archived] = await plan_big_plans(world, week_after, big_plan.ref_id)
    await plan_big_plans(world, this_week, other.ref_id)
    await world.execute(
        TimePlanActivityArchiveUseCase,
        TimePlanActivityArchiveArgs(ref_id=archived.ref_id),
    )

    live = await _find(world, big_plan_link(big_plan))
    everything = await _find(world, big_plan_link(big_plan), allow_archived=True)

    assert {
        (e.time_plan.ref_id, e.time_plan_activity.ref_id) for e in live.entries
    } == {(this_week.ref_id, first.ref_id), (next_week.ref_id, second.ref_id)}
    assert {e.time_plan_activity.ref_id for e in everything.entries} == {
        first.ref_id,
        second.ref_id,
        archived.ref_id,
    }


async def test_only_what_one_may_read_is_found(world: World) -> None:
    """The activities of plans shared with one; none for a stranger."""
    bob = await another_user(world, "Bob")
    this_week = await a_time_plan(world)
    next_week = await a_time_plan(world, right_now="2026-06-22")
    big_plan = await a_big_plan(world, "Move house")
    [shared] = await plan_big_plans(world, this_week, big_plan.ref_id)
    await plan_big_plans(world, next_week, big_plan.ref_id)
    await invite(world, time_plan_link(this_week), bob, level=AccessLevel.READER)

    result = await _find(world, big_plan_link(big_plan), as_user=bob)

    assert [e.time_plan_activity.ref_id for e in result.entries] == [shared.ref_id]
    assert [e.time_plan.ref_id for e in result.entries] == [this_week.ref_id]


async def test_a_target_never_planned_has_none(world: World) -> None:
    """And the plans are not looked at."""
    big_plan = await a_big_plan(world, "Move house")

    result = await _find(world, big_plan_link(big_plan))

    assert result.entries == []


async def test_time_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    big_plan = await a_big_plan(world, "Move house")
    await world.set_workspace_feature(WorkspaceFeature.TIME_PLANS, False)

    with pytest.raises(UnavailableForContextError):
        await _find(world, big_plan_link(big_plan))
