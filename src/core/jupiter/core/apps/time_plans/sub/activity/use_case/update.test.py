"""Tests for changing what a time plan activity is about."""

import pytest
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.time_plans.root import TimePlan
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.time_plans.sub.activity.use_case.update import (
    TimePlanActivityUpdateArgs,
    TimePlanActivityUpdateResult,
    TimePlanActivityUpdateUseCase,
)
from jupiter.core.apps.time_plans.testing.builders import (
    a_time_plan,
    load_activity,
    plan_big_plans,
    time_plan_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError


async def _an_activity(world: World) -> TimePlanActivity:
    plan = await a_time_plan(world)
    big_plan = await a_big_plan(world, "Move house")
    [activity] = await plan_big_plans(world, plan, big_plan.ref_id)
    return activity


async def _plan_of(world: World, activity: TimePlanActivity) -> TimePlan:
    async with world.uow() as uow:
        return await uow.get_for(TimePlan).load_by_id(activity.time_plan.ref_id)


async def _update(
    world: World,
    activity: TimePlanActivity,
    *,
    kind: UpdateAction[TimePlanActivityKind] | None = None,
    feasability: UpdateAction[TimePlanActivityFeasability] | None = None,
    as_user: EntityId | None = None,
) -> TimePlanActivityUpdateResult:
    return await world.execute(
        TimePlanActivityUpdateUseCase,
        TimePlanActivityUpdateArgs(
            ref_id=activity.ref_id,
            kind=kind or UpdateAction.do_nothing(),
            feasability=feasability or UpdateAction.do_nothing(),
        ),
        as_user=as_user,
    )


async def test_the_kind_and_feasability_change(world: World) -> None:
    """Each only when asked."""
    activity = await _an_activity(world)

    result = await _update(
        world, activity, kind=UpdateAction.change_to(TimePlanActivityKind.FINISH)
    )
    await _update(
        world,
        activity,
        feasability=UpdateAction.change_to(TimePlanActivityFeasability.STRETCH),
    )

    assert result.updated_time_plan_activity.kind == TimePlanActivityKind.FINISH
    assert (
        result.updated_time_plan_activity.feasability
        == TimePlanActivityFeasability.MUST_DO
    )
    stored = await load_activity(world, activity)
    assert stored.kind == TimePlanActivityKind.FINISH
    assert stored.feasability == TimePlanActivityFeasability.STRETCH
    assert stored.target == activity.target


async def test_a_writer_of_a_shared_plan_changes_it_and_a_reader_does_not(
    world: World,
) -> None:
    """The plan's activities are shared with it."""
    bob = await another_user(world, "Bob")
    carol = await another_user(world, "Carol", "carol@example.com")
    activity = await _an_activity(world)
    plan_link = time_plan_link(await _plan_of(world, activity))
    await invite(world, plan_link, bob, level=AccessLevel.WRITER)
    await invite(world, plan_link, carol, level=AccessLevel.READER)

    await _update(
        world,
        activity,
        kind=UpdateAction.change_to(TimePlanActivityKind.FINISH),
        as_user=bob,
    )
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(
            world,
            activity,
            feasability=UpdateAction.change_to(TimePlanActivityFeasability.STRETCH),
            as_user=carol,
        )

    stored = await load_activity(world, activity)
    assert stored.kind == TimePlanActivityKind.FINISH
    assert stored.feasability == TimePlanActivityFeasability.MUST_DO


async def test_time_plans_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    activity = await _an_activity(world)
    await world.set_workspace_feature(WorkspaceFeature.TIME_PLANS, False)

    with pytest.raises(UnavailableForContextError):
        await _update(
            world, activity, kind=UpdateAction.change_to(TimePlanActivityKind.FINISH)
        )
