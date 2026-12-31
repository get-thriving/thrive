"""Tests for changing when a time plan is for, and what of the life plan it is about."""

import pytest
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
    the_root_aspect,
)
from jupiter.core.apps.time_plans.root import (
    CannotModifyGeneratedTimePlanError,
    TimePlan,
    TimePlanExistsForDatePeriodCombinationError,
)
from jupiter.core.apps.time_plans.testing.builders import (
    a_generated_time_plan,
    a_time_plan,
    life_plan_links_of,
    load_time_plan,
    time_plan_link,
)
from jupiter.core.apps.time_plans.use_case.change_time_config import (
    TimePlanChangeTimeConfigArgs,
    TimePlanChangeTimeConfigUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    workspace_of,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError


def _ids(ref_ids: list[EntityId] | None) -> UpdateAction[list[EntityId]]:
    return (
        UpdateAction.do_nothing()
        if ref_ids is None
        else UpdateAction.change_to(ref_ids)
    )


async def _change(
    world: World,
    time_plan: TimePlan,
    *,
    right_now: str | None = None,
    period: RecurringTaskPeriod | None = None,
    chapters: list[EntityId] | None = None,
    aspects: list[EntityId] | None = None,
    goals: list[EntityId] | None = None,
    as_user: EntityId | None = None,
) -> None:
    await world.execute(
        TimePlanChangeTimeConfigUseCase,
        TimePlanChangeTimeConfigArgs(
            ref_id=time_plan.ref_id,
            right_now=(
                UpdateAction.do_nothing()
                if right_now is None
                else UpdateAction.change_to(ADate.from_str(right_now))
            ),
            period=(
                UpdateAction.do_nothing()
                if period is None
                else UpdateAction.change_to(period)
            ),
            chapter_ref_ids=_ids(chapters),
            aspect_ref_ids=_ids(aspects),
            goal_ref_ids=_ids(goals),
        ),
        as_user=as_user,
    )


async def test_a_plan_can_move_to_another_day_and_period(world: World) -> None:
    """Its name, timeline and dates follow."""
    plan = await a_time_plan(world)

    await _change(
        world, plan, right_now="2026-07-02", period=RecurringTaskPeriod.MONTHLY
    )

    moved = await load_time_plan(world, plan)
    assert moved.period == RecurringTaskPeriod.MONTHLY
    assert moved.right_now == ADate.from_str("2026-07-02")
    assert moved.start_date == ADate.from_str("2026-07-01")
    assert moved.end_date == ADate.from_str("2026-07-31")
    assert moved.name == TimePlan.build_name(
        ADate.from_str("2026-07-02"), RecurringTaskPeriod.MONTHLY
    )
    assert moved.timeline != plan.timeline


async def test_it_cannot_move_onto_another_plan(world: World) -> None:
    """There is one plan for a period and day."""
    plan = await a_time_plan(world)
    await a_time_plan(world, RecurringTaskPeriod.WEEKLY, "2026-06-22")

    with pytest.raises(TimePlanExistsForDatePeriodCombinationError):
        await _change(world, plan, right_now="2026-06-23")


async def test_a_generated_plan_keeps_its_day_but_not_its_links(world: World) -> None:
    """Its time comes from the settings, what it is about from its writer."""
    aspect = await an_aspect(world, "Health")
    plan = await a_generated_time_plan(world)

    with pytest.raises(CannotModifyGeneratedTimePlanError):
        await _change(world, plan, right_now="2026-06-22")
    await _change(world, plan, aspects=[aspect.ref_id])

    assert await life_plan_links_of(world, plan) == ([], [aspect.ref_id], [])


async def test_the_links_change_to_what_is_asked(world: World) -> None:
    """Added, kept and dropped, each kind on its own."""
    health = await an_aspect(world, "Health")
    work = await an_aspect(world, "Work")
    chapter = await a_chapter(world, health)
    goal = await a_goal(world, health)
    plan = await a_time_plan(world)
    await _change(world, plan, aspects=[health.ref_id], chapters=[chapter.ref_id])

    await _change(
        world, plan, aspects=[work.ref_id, health.ref_id], goals=[goal.ref_id]
    )
    assert await life_plan_links_of(world, plan) == (
        [chapter.ref_id],
        [health.ref_id, work.ref_id],
        [goal.ref_id],
    )

    await _change(world, plan, aspects=[work.ref_id], chapters=[], goals=[])
    assert await life_plan_links_of(world, plan) == ([], [work.ref_id], [])


async def test_moving_a_plan_keeps_its_links(world: World) -> None:
    """Only what is asked to change does."""
    health = await an_aspect(world, "Health")
    plan = await a_time_plan(world)
    await _change(world, plan, aspects=[health.ref_id])

    await _change(world, plan, right_now="2026-06-22")

    assert await life_plan_links_of(world, plan) == ([], [health.ref_id], [])


async def test_it_links_to_at_most_three_of_each(world: World) -> None:
    """Counting those it keeps."""
    aspects = [await an_aspect(world, name) for name in "ABCD"]
    chapters = [await a_chapter(world, aspects[0], name) for name in "ABCD"]
    goals = [await a_goal(world, aspects[0], name) for name in "ABCD"]
    plan = await a_time_plan(world)

    with pytest.raises(InputValidationError, match="at most 3 aspects"):
        await _change(world, plan, aspects=[a.ref_id for a in aspects])
    with pytest.raises(InputValidationError, match="at most 3 chapters"):
        await _change(world, plan, chapters=[c.ref_id for c in chapters])
    with pytest.raises(InputValidationError, match="at most 3 goals"):
        await _change(world, plan, goals=[g.ref_id for g in goals])

    assert await life_plan_links_of(world, plan) == ([], [], [])


async def test_without_the_life_plan_links_cannot_be_made(world: World) -> None:
    """But dropping them all is no change at all."""
    aspect = await an_aspect(world, "Health")
    plan = await a_time_plan(world)
    await _change(world, plan, aspects=[aspect.ref_id])
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _change(world, plan, aspects=[aspect.ref_id])
    await _change(world, plan, aspects=[])

    assert await life_plan_links_of(world, plan) == ([], [aspect.ref_id], [])


async def test_it_cannot_link_to_someone_elses_life_plan(world: World) -> None:
    """Which its writer cannot see."""
    bob = await another_user(world)
    bobs_root = await the_root_aspect(world, await workspace_of(world, bob))
    bobs_aspect = await an_aspect(world, "Bob's", parent=bobs_root, as_user=bob)
    plan = await a_time_plan(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _change(world, plan, aspects=[bobs_aspect.ref_id])


async def test_a_writer_of_a_shared_plan_changes_it_in_its_owners_life_plan(
    world: World,
) -> None:
    """They keep or drop the owner's links, and cannot bring in their own."""
    bob = await another_user(world)
    health = await an_aspect(world, "Health")
    plan = await a_time_plan(world)
    await _change(world, plan, aspects=[health.ref_id])
    await invite(world, time_plan_link(plan), bob, level=AccessLevel.WRITER)
    bobs_root = await the_root_aspect(world, await workspace_of(world, bob))
    bobs_aspect = await an_aspect(world, "Bob's", parent=bobs_root, as_user=bob)

    with pytest.raises(InputValidationError, match="not in the workspace of the time"):
        await _change(
            world, plan, aspects=[health.ref_id, bobs_aspect.ref_id], as_user=bob
        )
    await _change(world, plan, right_now="2026-06-22", as_user=bob)
    assert await life_plan_links_of(world, plan) == ([], [health.ref_id], [])

    await _change(world, plan, aspects=[], as_user=bob)
    assert await life_plan_links_of(world, plan) == ([], [], [])


async def test_a_reader_of_a_shared_plan_cannot_change_it(world: World) -> None:
    """Nor can anyone it was not shared with."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    plan = await a_time_plan(world)
    await invite(world, time_plan_link(plan), bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _change(world, plan, right_now="2026-06-22", as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _change(world, plan, right_now="2026-06-22", as_user=carol)

    assert (await load_time_plan(world, plan)).right_now == plan.right_now
