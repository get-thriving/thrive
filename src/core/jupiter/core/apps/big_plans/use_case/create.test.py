"""Tests for creating a big plan."""

from typing import Any

import pytest
from jupiter.core.apps.big_plans.stats import BigPlanStatsRepository
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.big_plans.testing.builders import (
    a_big_plan,
    big_plan_create_args,
    big_plan_link,
)
from jupiter.core.apps.big_plans.use_case.archive import (
    BigPlanArchiveArgs,
    BigPlanArchiveUseCase,
)
from jupiter.core.apps.big_plans.use_case.create import BigPlanCreateUseCase
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
    the_root_aspect,
)
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.testing.builders import a_weekly_time_plan
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_big_plan_starts_in_the_root_aspect(world: World) -> None:
    """Not started, with empty stats and nothing hanging off it."""
    result = await world.execute(BigPlanCreateUseCase, big_plan_create_args())

    big_plan = result.new_big_plan
    assert big_plan.status == BigPlanStatus.NOT_STARTED
    assert big_plan.aspect_ref_id == (await the_root_aspect(world)).ref_id
    assert result.new_time_plan_activity is None
    async with world.uow() as uow:
        stats = await uow.get(BigPlanStatsRepository).load_by_key_optional(
            big_plan.ref_id
        )
    assert stats is not None
    assert (stats.all_inbox_tasks_cnt, stats.completed_inbox_tasks_cnt) == (0, 0)
    left = await what_hangs_off(world, big_plan_link(big_plan))
    assert all(found == [] for found in left.values())


async def test_a_big_plan_goes_where_it_is_put_in_the_life_plan(world: World) -> None:
    """An aspect, and a chapter and a goal of that aspect."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)

    big_plan = await a_big_plan(
        world,
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )

    assert (big_plan.aspect_ref_id, big_plan.chapter_ref_id, big_plan.goal_ref_id) == (
        aspect.ref_id,
        chapter.ref_id,
        goal.ref_id,
    )


async def test_a_chapter_or_goal_of_another_aspect_is_refused(world: World) -> None:
    """They must belong to the big plan's aspect, the root one by default."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)

    with pytest.raises(InputValidationError, match="Chapter does not belong"):
        await a_big_plan(world, chapter_ref_id=chapter.ref_id)
    with pytest.raises(InputValidationError, match="Goal does not belong"):
        await a_big_plan(world, goal_ref_id=goal.ref_id)


@pytest.mark.parametrize("field", ["aspect_ref_id", "chapter_ref_id", "goal_ref_id"])
async def test_without_a_life_plan_there_is_nowhere_to_put_it(
    world: World, field: str
) -> None:
    """Any life plan link is refused."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)
    link: dict[str, Any] = {field: EntityId("1")}

    with pytest.raises(UnavailableForContextError):
        await a_big_plan(world, **link)


async def test_without_a_life_plan_a_big_plan_is_still_made(world: World) -> None:
    """Outside of it."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    big_plan = await a_big_plan(world, "Move house")

    assert str(big_plan.name) == "Move house"
    assert big_plan.goal_ref_id is None


async def test_a_big_plan_can_go_straight_into_a_time_plan(world: World) -> None:
    """As an activity of it, of a kind and feasability."""
    time_plan_ref_id = await a_weekly_time_plan(world)

    result = await world.execute(
        BigPlanCreateUseCase,
        big_plan_create_args(
            time_plan_ref_id=time_plan_ref_id,
            time_plan_activity_kind=TimePlanActivityKind.MAKE_PROGRESS,
            time_plan_activity_feasability=TimePlanActivityFeasability.NICE_TO_HAVE,
        ),
    )

    activity = result.new_time_plan_activity
    assert activity is not None
    assert activity.time_plan.ref_id == time_plan_ref_id
    assert activity.target == big_plan_link(result.new_big_plan)
    assert activity.kind == TimePlanActivityKind.MAKE_PROGRESS
    assert activity.feasability == TimePlanActivityFeasability.NICE_TO_HAVE


@pytest.mark.parametrize(
    ("kind", "feasability", "message"),
    [
        (None, TimePlanActivityFeasability.MUST_DO, "activity kind"),
        (TimePlanActivityKind.FINISH, None, "activity feasability"),
    ],
)
async def test_a_time_plan_activity_needs_a_kind_and_feasability(
    world: World,
    kind: TimePlanActivityKind | None,
    feasability: TimePlanActivityFeasability | None,
    message: str,
) -> None:
    """Both of them."""
    time_plan_ref_id = await a_weekly_time_plan(world)

    with pytest.raises(InputValidationError, match=message):
        await a_big_plan(
            world,
            time_plan_ref_id=time_plan_ref_id,
            time_plan_activity_kind=kind,
            time_plan_activity_feasability=feasability,
        )


async def test_a_big_plan_depends_on_others_once_each(world: World) -> None:
    """Repeats are dropped."""
    first = await a_big_plan(world, "Sell car")
    second = await a_big_plan(world, "Buy van")

    big_plan = await a_big_plan(
        world, dependency_ref_ids=[first.ref_id, second.ref_id, first.ref_id]
    )

    assert big_plan.dependency_ref_ids == [first.ref_id, second.ref_id]


async def test_an_archived_dependency_is_refused(world: World) -> None:
    """It is as good as gone."""
    other = await a_big_plan(world, "Sell car")
    await world.execute(BigPlanArchiveUseCase, BigPlanArchiveArgs(ref_id=other.ref_id))

    with pytest.raises(InputValidationError, match="could not be found"):
        await a_big_plan(world, dependency_ref_ids=[other.ref_id])


async def test_a_dependency_must_be_readable(world: World) -> None:
    """A shared one is, a stranger's is not."""
    bob = await another_user(world)
    shared = await a_big_plan(world, "Sell car")
    private = await a_big_plan(world, "Buy van")
    await invite(world, big_plan_link(shared), bob, level=AccessLevel.READER)

    big_plan = await a_big_plan(world, dependency_ref_ids=[shared.ref_id], as_user=bob)

    assert big_plan.dependency_ref_ids == [shared.ref_id]
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await a_big_plan(world, dependency_ref_ids=[private.ref_id], as_user=bob)


async def test_a_big_plan_is_actionable_no_later_than_it_is_due(world: World) -> None:
    """The dates are checked."""
    with pytest.raises(InputValidationError):
        await a_big_plan(
            world,
            actionable_date=ADate.from_str("2026-07-02"),
            due_date=ADate.from_str("2026-07-01"),
        )


async def test_without_big_plans_none_is_made(world: World) -> None:
    """The feature is off for the workspace."""
    await world.set_workspace_feature(WorkspaceFeature.BIG_PLANS, False)

    with pytest.raises(UnavailableForContextError):
        await a_big_plan(world)
