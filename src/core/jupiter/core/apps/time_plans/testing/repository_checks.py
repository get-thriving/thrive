"""What the time plan repositories do, on each backend. See ADR 0027."""

import pytest
from jupiter.core.apps.life_plan.testing.builders import a_chapter, a_goal, an_aspect
from jupiter.core.apps.time_plans.life_plan_links import (
    TimePlanAspectLink,
    TimePlanAspectLinkRepository,
    TimePlanChapterLink,
    TimePlanChapterLinkRepository,
    TimePlanGoalLink,
    TimePlanGoalLinkRepository,
)
from jupiter.core.apps.time_plans.root import (
    TimePlan,
    TimePlanExistsForDatePeriodCombinationError,
    TimePlanRepository,
)
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.apps.time_plans.sub.activity.root import (
    TimePlanActivity,
    TimePlanActivityRespository,
    TimePlanAlreadyAssociatedWithTargetError,
)
from jupiter.core.apps.time_plans.testing.builders import (
    a_time_plan,
    the_time_plan_domain,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.repository import (
    RecordAlreadyExistsError,
    RecordNotFoundError,
)

_DAILY = RecurringTaskPeriod.DAILY
_WEEKLY = RecurringTaskPeriod.WEEKLY
_MONTHLY = RecurringTaskPeriod.MONTHLY
_QUARTERLY = RecurringTaskPeriod.QUARTERLY


async def repositories_are(
    world: World,
    time_plans: type,
    activities: type,
    chapter_links: type,
    aspect_links: type,
    goal_links: type,
) -> None:
    """The storage hands out the repositories of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get_for(TimePlan), time_plans)
        assert isinstance(uow.get_for(TimePlanActivity), activities)
        assert isinstance(uow.get_for_record(TimePlanChapterLink), chapter_links)
        assert isinstance(uow.get_for_record(TimePlanAspectLink), aspect_links)
        assert isinstance(uow.get_for_record(TimePlanGoalLink), goal_links)


async def _archive(world: World, time_plan: TimePlan) -> None:
    async with world.uow() as uow:
        await uow.get_for(TimePlan).save(
            time_plan.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )


def _days(time_plans: list[TimePlan]) -> list[str]:
    return sorted(str(time_plan.right_now) for time_plan in time_plans)


async def the_plans_of_a_range_are_found_by_period(world: World) -> None:
    """Those of the periods asked for, made for a day in the range."""
    domain = await the_time_plan_domain(world)
    monday = await a_time_plan(world, _DAILY, "2026-06-15")
    await a_time_plan(world, _DAILY, "2026-06-21")
    await a_time_plan(world, _DAILY, "2026-06-22")
    await a_time_plan(world, _WEEKLY, "2026-06-15")
    await _archive(world, monday)

    async with world.uow() as uow:
        repository = uow.get(TimePlanRepository)

        async def _find(
            periods: list[RecurringTaskPeriod],
            allow_archived: bool | JupiterArchivalReason = False,
        ) -> list[str]:
            return _days(
                await repository.find_all_in_range(
                    parent_ref_id=domain.ref_id,
                    allow_archived=allow_archived,
                    filter_periods=periods,
                    filter_start_date=ADate.from_str("2026-06-15"),
                    filter_end_date=ADate.from_str("2026-06-21"),
                )
            )

        live = await _find([_DAILY])
        archived_too = await _find([_DAILY], allow_archived=True)
        by_user = await _find([_DAILY], allow_archived=JupiterArchivalReason.USER)
        all_periods = await _find([_DAILY, _WEEKLY], allow_archived=True)
        nothing = await _find([])

    assert live == ["2026-06-21"]
    assert archived_too == ["2026-06-15", "2026-06-21"]
    assert by_user == ["2026-06-15", "2026-06-21"]
    assert all_periods == ["2026-06-15", "2026-06-15", "2026-06-21"]
    assert nothing == []


async def the_nearest_higher_plan_is_found(world: World) -> None:
    """Of the smallest period above that holds the day, and none if none does."""
    domain = await the_time_plan_domain(world)
    quarter = await a_time_plan(world, _QUARTERLY, "2026-04-01")
    month = await a_time_plan(world, _MONTHLY, "2026-06-01")

    async def _higher(period: RecurringTaskPeriod, day: str) -> TimePlan | None:
        async with world.uow() as uow:
            return await uow.get(TimePlanRepository).find_higher(
                parent_ref_id=domain.ref_id,
                allow_archived=False,
                period=period,
                right_now=ADate.from_str(day),
            )

    above_a_day = await _higher(_DAILY, "2026-06-16")
    above_a_week = await _higher(_WEEKLY, "2026-06-15")
    above_the_month = await _higher(_MONTHLY, "2026-06-01")
    in_another_quarter = await _higher(_MONTHLY, "2026-07-01")
    await _archive(world, month)
    with_the_month_archived = await _higher(_DAILY, "2026-06-16")

    assert above_a_day is not None
    assert above_a_day.ref_id == month.ref_id
    assert above_a_week is not None
    assert above_a_week.ref_id == month.ref_id
    assert above_the_month is not None
    assert above_the_month.ref_id == quarter.ref_id
    assert in_another_quarter is None
    assert with_the_month_archived is not None
    assert with_the_month_archived.ref_id == quarter.ref_id


async def the_previous_plan_is_the_latest_before(world: World) -> None:
    """Of the same period, archived ones only when asked for."""
    domain = await the_time_plan_domain(world)
    first = await a_time_plan(world, _WEEKLY, "2026-06-01")
    second = await a_time_plan(world, _WEEKLY, "2026-06-08")
    await a_time_plan(world, _DAILY, "2026-06-14")

    async def _previous(day: str, allow_archived: bool = False) -> TimePlan | None:
        async with world.uow() as uow:
            return await uow.get(TimePlanRepository).find_previous(
                parent_ref_id=domain.ref_id,
                allow_archived=allow_archived,
                period=_WEEKLY,
                right_now=ADate.from_str(day),
            )

    before_the_third = await _previous("2026-06-15")
    before_the_first = await _previous("2026-06-01")
    await _archive(world, second)
    skipping_the_archived = await _previous("2026-06-15")
    with_the_archived = await _previous("2026-06-15", allow_archived=True)

    assert before_the_third is not None
    assert before_the_third.ref_id == second.ref_id
    assert before_the_first is None
    assert skipping_the_archived is not None
    assert skipping_the_archived.ref_id == first.ref_id
    assert with_the_archived is not None
    assert with_the_archived.ref_id == second.ref_id


async def there_is_one_live_plan_per_period_and_time(world: World) -> None:
    """Another for the same week is refused, until the first is archived."""
    first = await a_time_plan(world, _WEEKLY, "2026-06-15")

    with pytest.raises(TimePlanExistsForDatePeriodCombinationError):
        await a_time_plan(world, _WEEKLY, "2026-06-17")
    await _archive(world, first)
    second = await a_time_plan(world, _WEEKLY, "2026-06-17")

    assert second.ref_id != first.ref_id


async def the_plans_with_a_target_are_found_through_their_activities(
    world: World,
) -> None:
    """One activity per target in a plan, archived ones only when asked for."""
    first = await a_time_plan(world, _WEEKLY, "2026-06-15")
    second = await a_time_plan(world, _DAILY, "2026-06-16")
    target = EntityLink.std(NamedEntityTag.BIG_PLAN.value, EntityId("42"))
    other = EntityLink.std(NamedEntityTag.BIG_PLAN.value, EntityId("43"))

    def _activity(time_plan: TimePlan, ref_id: str = "42") -> TimePlanActivity:
        return TimePlanActivity.new_activity_for_big_plan(
            world.domain_context(),
            time_plan_ref_id=time_plan.ref_id,
            big_plan_ref_id=EntityId(ref_id),
            kind=TimePlanActivityKind.MAKE_PROGRESS,
            feasability=TimePlanActivityFeasability.MUST_DO,
        )

    async with world.uow() as uow:
        repository = uow.get(TimePlanActivityRespository)
        await repository.create(_activity(first))
        in_second = await repository.create(_activity(second))
        await repository.create(_activity(second, "43"))
        await repository.save(
            in_second.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )
        with pytest.raises(TimePlanAlreadyAssociatedWithTargetError):
            await repository.create(_activity(first))

    async with world.uow() as uow:
        repository = uow.get(TimePlanActivityRespository)
        live = await repository.find_all_with_target(target)
        all_of_them = await repository.find_all_with_target(target, allow_archived=True)
        by_user = await repository.find_all_with_target(
            target, allow_archived=[JupiterArchivalReason.USER]
        )
        for_other = await repository.find_all_with_target(other)

    assert live == [first.ref_id]
    assert sorted(all_of_them, key=EntityId.as_int) == [first.ref_id, second.ref_id]
    assert sorted(by_user, key=EntityId.as_int) == [first.ref_id, second.ref_id]
    assert for_other == [second.ref_id]


async def the_life_plan_links_are_kept_and_let_go(world: World) -> None:
    """Of a time plan or of a chapter, aspect or goal, once each."""
    health = await an_aspect(world)
    chapter = await a_chapter(world, health)
    goal = await a_goal(world, health)
    first = await a_time_plan(world, _WEEKLY, "2026-06-15")
    second = await a_time_plan(world, _DAILY, "2026-06-16")
    ctx = world.domain_context()

    async with world.uow() as uow:
        chapters = uow.get(TimePlanChapterLinkRepository)
        aspects = uow.get(TimePlanAspectLinkRepository)
        goals = uow.get(TimePlanGoalLinkRepository)
        for time_plan in (first, second):
            await chapters.create(
                TimePlanChapterLink.new_link(ctx, time_plan.ref_id, chapter.ref_id)
            )
            await aspects.create(
                TimePlanAspectLink.new_link(ctx, time_plan.ref_id, health.ref_id)
            )
            await goals.create(
                TimePlanGoalLink.new_link(ctx, time_plan.ref_id, goal.ref_id)
            )

    # A failed insert spoils the rest of a transaction on Postgres.
    async with world.uow() as uow:
        with pytest.raises(RecordAlreadyExistsError):
            await uow.get(TimePlanChapterLinkRepository).create(
                TimePlanChapterLink.new_link(ctx, first.ref_id, chapter.ref_id)
            )
    async with world.uow() as uow:
        with pytest.raises(RecordAlreadyExistsError):
            await uow.get(TimePlanAspectLinkRepository).create(
                TimePlanAspectLink.new_link(ctx, first.ref_id, health.ref_id)
            )
    async with world.uow() as uow:
        with pytest.raises(RecordAlreadyExistsError):
            await uow.get(TimePlanGoalLinkRepository).create(
                TimePlanGoalLink.new_link(ctx, first.ref_id, goal.ref_id)
            )

    async with world.uow() as uow:
        chapters = uow.get(TimePlanChapterLinkRepository)
        aspects = uow.get(TimePlanAspectLinkRepository)
        goals = uow.get(TimePlanGoalLinkRepository)
        saved = await chapters.save(
            TimePlanChapterLink.new_link(ctx, first.ref_id, chapter.ref_id)
        )
        await aspects.save(
            TimePlanAspectLink.new_link(ctx, first.ref_id, health.ref_id)
        )
        await goals.save(TimePlanGoalLink.new_link(ctx, first.ref_id, goal.ref_id))
        both = await chapters.find_all([first.ref_id, second.ref_id])
        found = await chapters.load_by_key_optional((first.ref_id, chapter.ref_id))
        assert await aspects.load_by_key_optional((first.ref_id, health.ref_id))
        assert await goals.load_by_key_optional((first.ref_id, goal.ref_id))
        assert len(await aspects.find_all([first.ref_id, second.ref_id])) == 2
        assert len(await goals.find_all(first.ref_id)) == 1

    assert saved.raw_key == (first.ref_id, chapter.ref_id)
    assert len(both) == 2
    assert found is not None

    async with world.uow() as uow:
        chapters = uow.get(TimePlanChapterLinkRepository)
        aspects = uow.get(TimePlanAspectLinkRepository)
        goals = uow.get(TimePlanGoalLinkRepository)
        await chapters.remove_all_for_time_plan(first.ref_id)
        await aspects.remove_all_for_time_plan(first.ref_id)
        await goals.remove_all_for_time_plan(first.ref_id)
        assert await chapters.find_all(first.ref_id) == []
        assert await aspects.find_all(first.ref_id) == []
        assert await goals.find_all(first.ref_id) == []
        assert len(await chapters.find_all(second.ref_id)) == 1

        await chapters.remove((second.ref_id, chapter.ref_id))
        await aspects.remove((second.ref_id, health.ref_id))
        await goals.remove((second.ref_id, goal.ref_id))
        assert (
            await chapters.load_by_key_optional((second.ref_id, chapter.ref_id)) is None
        )
        assert (
            await aspects.load_by_key_optional((second.ref_id, health.ref_id)) is None
        )
        assert await goals.load_by_key_optional((second.ref_id, goal.ref_id)) is None

        await chapters.create(
            TimePlanChapterLink.new_link(ctx, second.ref_id, chapter.ref_id)
        )
        await aspects.create(
            TimePlanAspectLink.new_link(ctx, second.ref_id, health.ref_id)
        )
        await goals.create(TimePlanGoalLink.new_link(ctx, second.ref_id, goal.ref_id))
        await chapters.remove_all_for_chapter(chapter.ref_id)
        await aspects.remove_all_for_aspect(health.ref_id)
        await goals.remove_all_for_goal(goal.ref_id)
        assert await chapters.find_all(second.ref_id) == []
        assert await aspects.find_all(second.ref_id) == []
        assert await goals.find_all(second.ref_id) == []


async def a_missing_life_plan_link_is_not_found(world: World) -> None:
    """Neither saved nor removed."""
    health = await an_aspect(world)
    chapter = await a_chapter(world, health)
    goal = await a_goal(world, health)
    time_plan = await a_time_plan(world)
    ctx = world.domain_context()

    async with world.uow() as uow:
        chapters = uow.get(TimePlanChapterLinkRepository)
        aspects = uow.get(TimePlanAspectLinkRepository)
        goals = uow.get(TimePlanGoalLinkRepository)
        with pytest.raises(RecordNotFoundError):
            await chapters.save(
                TimePlanChapterLink.new_link(ctx, time_plan.ref_id, chapter.ref_id)
            )
        with pytest.raises(RecordNotFoundError):
            await aspects.save(
                TimePlanAspectLink.new_link(ctx, time_plan.ref_id, health.ref_id)
            )
        with pytest.raises(RecordNotFoundError):
            await goals.save(
                TimePlanGoalLink.new_link(ctx, time_plan.ref_id, goal.ref_id)
            )
        with pytest.raises(RecordNotFoundError):
            await chapters.remove((time_plan.ref_id, chapter.ref_id))
        with pytest.raises(RecordNotFoundError):
            await aspects.remove((time_plan.ref_id, health.ref_id))
        with pytest.raises(RecordNotFoundError):
            await goals.remove((time_plan.ref_id, goal.ref_id))
        assert (
            await aspects.load_by_key_optional((time_plan.ref_id, health.ref_id))
            is None
        )
        assert (
            await chapters.load_by_key_optional((time_plan.ref_id, chapter.ref_id))
            is None
        )
