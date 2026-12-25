"""Tests for making a time plan by hand."""

import pytest
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
    the_root_aspect,
)
from jupiter.core.apps.time_plans.root import (
    TimePlan,
    TimePlanExistsForDatePeriodCombinationError,
)
from jupiter.core.apps.time_plans.source import TimePlanSource
from jupiter.core.apps.time_plans.testing.builders import (
    a_question,
    a_time_plan_with_its_note,
    life_plan_links_of,
    time_plan_link,
    time_plans_of,
)
from jupiter.core.apps.time_plans.use_case.create import (
    TimePlanCreateArgs,
    TimePlanCreateResult,
    TimePlanCreateUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    status_of,
    store_grant,
    store_status,
    workspace_of,
)
from jupiter.core.common.sub.notes.content_block import HeadingBlock
from jupiter.core.features import WorkspaceFeature
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError

_WEEKLY = RecurringTaskPeriod.WEEKLY


async def _create(
    world: World, *, as_user: EntityId | None = None, **fields: object
) -> TimePlanCreateResult:
    args: dict[str, object] = {"right_now": ADate.from_str("2026-06-15")}
    args["period"] = _WEEKLY
    args.update(fields)
    return await world.execute(
        TimePlanCreateUseCase,
        TimePlanCreateArgs(**args),  # type: ignore[arg-type]
        as_user=as_user,
    )


def _headings(result: TimePlanCreateResult) -> list[str]:
    return [b.text for b in result.new_note.content if isinstance(b, HeadingBlock)]


async def test_a_time_plan_is_made_with_a_note_to_write_it_in(world: World) -> None:
    """For the period its day is in, owned by whoever made it."""
    await a_question(world, "What went well?")

    result = await a_time_plan_with_its_note(world, _WEEKLY, "2026-06-17")

    plan = result.new_time_plan
    assert plan.source == TimePlanSource.USER
    assert plan.period == _WEEKLY
    assert plan.right_now == ADate.from_str("2026-06-17")
    assert plan.start_date == ADate.from_str("2026-06-15")
    assert plan.end_date == ADate.from_str("2026-06-21")
    assert [p.ref_id for p in await time_plans_of(world)] == [plan.ref_id]
    assert result.new_note.owner == time_plan_link(plan)
    assert _headings(result) == ["What went well?"]
    status = await status_of(world, time_plan_link(plan), world.user_ref_id)
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_the_note_can_ask_only_some_questions(world: World) -> None:
    """And take in the aspects of a longer period."""
    first = await a_question(world, "First", RecurringTaskPeriod.MONTHLY)
    await a_question(world, "Second", RecurringTaskPeriod.MONTHLY)
    await an_aspect(world, "Health")

    result = await _create(
        world,
        period=RecurringTaskPeriod.MONTHLY,
        question_ref_ids=[first.ref_id],
        include_aspects=True,
    )

    assert _headings(result) == ["First", "⭐ Health"]


async def test_there_is_one_plan_for_a_period_and_day(world: World) -> None:
    """Another for the same week is refused, another period is fine."""
    await _create(world)

    with pytest.raises(TimePlanExistsForDatePeriodCombinationError):
        await _create(world, right_now=ADate.from_str("2026-06-18"))
    monthly = await _create(world, period=RecurringTaskPeriod.MONTHLY)

    assert monthly.new_time_plan.period == RecurringTaskPeriod.MONTHLY


async def test_it_can_link_to_the_life_plan(world: World) -> None:
    """Chapters, aspects and goals, each once however often it is given."""
    aspect = await an_aspect(world, "Health")
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)

    result = await _create(
        world,
        chapter_ref_ids=[chapter.ref_id, chapter.ref_id],
        aspect_ref_ids=[aspect.ref_id],
        goal_ref_ids=[goal.ref_id],
    )

    assert await life_plan_links_of(world, result.new_time_plan) == (
        [chapter.ref_id],
        [aspect.ref_id],
        [goal.ref_id],
    )


async def test_it_links_to_at_most_three_of_each(world: World) -> None:
    """As many as the life plan allows."""
    aspects = [await an_aspect(world, name) for name in ("A", "B", "C", "D")]

    with pytest.raises(InputValidationError, match="at most 3 aspects"):
        await _create(world, aspect_ref_ids=[a.ref_id for a in aspects])
    chapters = [await a_chapter(world, aspects[0], name) for name in "ABCD"]
    with pytest.raises(InputValidationError, match="at most 3 chapters"):
        await _create(world, chapter_ref_ids=[c.ref_id for c in chapters])
    goals = [await a_goal(world, aspects[0], name) for name in "ABCD"]
    with pytest.raises(InputValidationError, match="at most 3 goals"):
        await _create(world, goal_ref_ids=[g.ref_id for g in goals])

    assert await time_plans_of(world) == []


async def test_without_the_life_plan_it_cannot_link_to_it(world: World) -> None:
    """But it can still be made."""
    aspect = await an_aspect(world, "Health")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _create(world, aspect_ref_ids=[aspect.ref_id])
    result = await _create(world)

    assert await life_plan_links_of(world, result.new_time_plan) == ([], [], [])


async def test_it_cannot_link_to_the_life_plan_of_another_workspace(
    world: World,
) -> None:
    """Not even what its maker was somehow let edit: a life plan is not shared."""
    bob = await another_user(world)
    bobs_root = await the_root_aspect(world, await workspace_of(world, bob))
    bobs_aspect = await an_aspect(world, "Bob's", parent=bobs_root, as_user=bob)
    bobs_chapter = await a_chapter(world, bobs_aspect, as_user=bob)
    bobs_goal = await a_goal(world, bobs_aspect, as_user=bob)
    for link in (
        EntityLink.std(NamedEntityTag.ASPECT.value, bobs_aspect.ref_id),
        EntityLink.std(NamedEntityTag.CHAPTER.value, bobs_chapter.ref_id),
        EntityLink.std(NamedEntityTag.GOAL.value, bobs_goal.ref_id),
    ):
        grant = await store_grant(world, link, world.user_ref_id, AccessLevel.WRITER)
        await store_status(
            world, link, world.user_ref_id, grant.ref_id, AccessLevel.WRITER
        )

    with pytest.raises(InputValidationError, match="Some aspects do not exist"):
        await _create(world, aspect_ref_ids=[bobs_aspect.ref_id])
    with pytest.raises(InputValidationError, match="Some chapters do not exist"):
        await _create(world, chapter_ref_ids=[bobs_chapter.ref_id])
    with pytest.raises(InputValidationError, match="Some goals do not exist"):
        await _create(world, goal_ref_ids=[bobs_goal.ref_id])

    assert await time_plans_of(world) == []


async def test_it_cannot_link_to_what_its_maker_cannot_see(world: World) -> None:
    """Someone else's life plan."""
    bob = await another_user(world)
    bobs_root = await the_root_aspect(world, await workspace_of(world, bob))
    bobs_aspect = await an_aspect(world, "Bob's", parent=bobs_root, as_user=bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _create(world, aspect_ref_ids=[bobs_aspect.ref_id])


async def test_each_user_makes_plans_in_their_own_workspace(world: World) -> None:
    """The same week is free for someone else."""
    bob = await another_user(world)
    await _create(world)

    bobs = await _create(world, as_user=bob)

    assert [p.ref_id for p in await time_plans_of(world)] != []
    bobs_plans = await time_plans_of(world, await workspace_of(world, bob))
    assert [p.ref_id for p in bobs_plans] == [bobs.new_time_plan.ref_id]
    assert isinstance(bobs.new_time_plan, TimePlan)


async def test_time_plans_need_the_feature(world: World) -> None:
    """Without it there is nothing to make."""
    await world.set_workspace_feature(WorkspaceFeature.TIME_PLANS, False)

    with pytest.raises(UnavailableForContextError):
        await _create(world)
