"""Tests for the service that loads the calendar of a period."""

import pytest
from jupiter.core.apps.calendar.service.load_for_date_and_period import (
    CalendarEventsStats,
    CalendarLoadForDateAndPeriodResult,
    CalendarLoadForDateAndPeriodService,
)
from jupiter.core.apps.calendar.testing.builders import (
    AFullWeek,
    a_block,
    a_full_week,
)
from jupiter.core.apps.chores.testing.builders import (
    a_chore,
    a_chore_stack,
    plan_chore_stacks,
    plan_chores,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    plan_habit_stacks,
    plan_habits,
    tasks_of,
)
from jupiter.core.apps.prm.sub.person.sub.occasion.root import Occasion
from jupiter.core.apps.schedule.domain import ScheduleDomain
from jupiter.core.apps.schedule.sub.stream.root import ScheduleStream
from jupiter.core.apps.time_plans.testing.builders import (
    activities_of,
    plan_big_plans,
    plan_inbox_tasks,
    time_plans_of,
)
from jupiter.core.common import schedules
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.contacts.sub.link.use_case.upsert import (
    ContactLinkUpsertArgs,
    ContactLinkUpsertUseCase,
)
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan
from jupiter.core.common.sub.locations.sub.link.use_case.upsert import (
    LocationLinkUpsertArgs,
    LocationLinkUpsertUseCase,
)
from jupiter.core.common.sub.locations.testing.builders import create_location
from jupiter.core.common.sub.tags.sub.link.use_case.upsert import (
    TagLinkUpsertArgs,
    TagLinkUpsertUseCase,
)
from jupiter.core.common.sub.tags.sub.tag.name import TagName
from jupiter.core.common.sub.time_events.domain import TimeEventDomain
from jupiter.core.common.sub.time_events.testing.builders import a_schedule_stream
from jupiter.core.crown_entity_reader import (
    AclCrownEntityReader,
    UnrestrictedCrownEntityReader,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.entity_name import NOT_USED_NAME
from jupiter.framework.errors import InputValidationError

_SERVICE = CalendarLoadForDateAndPeriodService


@pytest.mark.parametrize(
    ("period", "subperiod"),
    [
        (RecurringTaskPeriod.DAILY, None),
        (RecurringTaskPeriod.WEEKLY, None),
        (RecurringTaskPeriod.WEEKLY, RecurringTaskPeriod.DAILY),
        (RecurringTaskPeriod.YEARLY, RecurringTaskPeriod.QUARTERLY),
        (RecurringTaskPeriod.YEARLY, RecurringTaskPeriod.DAILY),
    ],
)
def test_no_subperiod_or_a_smaller_one_is_fine(
    period: RecurringTaskPeriod, subperiod: RecurringTaskPeriod | None
) -> None:
    """Stats can be by any smaller period, or not asked for."""
    _SERVICE.validate_stats_subperiod(period, subperiod)


@pytest.mark.parametrize(
    ("period", "subperiod", "message"),
    [
        (RecurringTaskPeriod.DAILY, RecurringTaskPeriod.DAILY, "not allowed for daily"),
        (RecurringTaskPeriod.MONTHLY, RecurringTaskPeriod.MONTHLY, "is not smaller"),
        (RecurringTaskPeriod.MONTHLY, RecurringTaskPeriod.YEARLY, "is not smaller"),
    ],
)
def test_the_same_or_a_bigger_subperiod_is_refused(
    period: RecurringTaskPeriod, subperiod: RecurringTaskPeriod, message: str
) -> None:
    """And a day has none smaller."""
    with pytest.raises(InputValidationError, match=message):
        _SERVICE.validate_stats_subperiod(period, subperiod)


@pytest.mark.parametrize(
    ("period", "right_now", "first", "end", "prev", "next_"),
    [
        (
            RecurringTaskPeriod.DAILY,
            "2026-06-17",
            "2026-06-17",
            "2026-06-17",
            "2026-06-16",
            "2026-06-18",
        ),
        (
            RecurringTaskPeriod.WEEKLY,
            "2026-06-17",
            "2026-06-15",
            "2026-06-21",
            "2026-06-08",
            "2026-06-22",
        ),
        (
            RecurringTaskPeriod.MONTHLY,
            "2026-01-31",
            "2026-01-01",
            "2026-01-31",
            "2025-12-01",
            "2026-02-01",
        ),
    ],
)
def test_the_period_and_the_ones_around_it(
    period: RecurringTaskPeriod,
    right_now: str,
    first: str,
    end: str,
    prev: str,
    next_: str,
) -> None:
    """The one a day is in, the one before and the one after."""
    schedule, prev_schedule, next_schedule = _SERVICE.compute_schedules(
        ADate.from_str(right_now), period
    )

    assert schedule.first_day == ADate.from_str(first)
    assert schedule.end_day == ADate.from_str(end)
    assert prev_schedule.first_day == ADate.from_str(prev)
    assert next_schedule.first_day == ADate.from_str(next_)


async def _domains(world: World) -> tuple[TimeEventDomain, ScheduleDomain]:
    async with world.uow() as uow:
        return (
            await uow.get_for(TimeEventDomain).load_by_parent(world.workspace_ref_id),
            await uow.get_for(ScheduleDomain).load_by_parent(world.workspace_ref_id),
        )


async def _streams(world: World, *ref_ids: EntityId) -> dict[EntityId, ScheduleStream]:
    async with world.uow() as uow:
        streams = await uow.get_for(ScheduleStream).find_all_generic(
            parent_ref_id=None, allow_archived=False, ref_id=list(ref_ids)
        )
    return {stream.ref_id: stream for stream in streams}


async def _load(
    world: World,
    week: AFullWeek,
    *,
    period: RecurringTaskPeriod = RecurringTaskPeriod.WEEKLY,
    stats_subperiod: RecurringTaskPeriod | None = None,
    schedule_stream_ref_id: EntityId | None = None,
) -> CalendarLoadForDateAndPeriodResult:
    time_event_domain, schedule_domain = await _domains(world)
    streams = await _streams(world, week.stream_ref_id)
    async with world.uow() as uow:
        return await _SERVICE().load(
            uow,
            await world.workspace(),
            ADate.from_str("2026-06-15"),
            period,
            stats_subperiod,
            time_event_domain,
            schedule_domain,
            streams,
            crown_entity_reader=AclCrownEntityReader(uow, world.user_ref_id),
            additional_timezones=[],
            schedule_stream_ref_id=schedule_stream_ref_id,
            user_ref_id=world.user_ref_id,
        )


async def test_the_tags_and_location_of_events_come_along(world: World) -> None:
    """For events in a day and of whole days."""
    week = await a_full_week(world)
    location = await create_location(world)
    for tag, ref_id in (
        (NamedEntityTag.SCHEDULE_EVENT_IN_DAY, week.event_in_day_ref_id),
        (NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS_BLOCK, week.event_full_days_ref_id),
    ):
        owner = EntityLink.std(tag.value, ref_id)
        await world.execute(
            TagLinkUpsertUseCase,
            TagLinkUpsertArgs(owner=owner, tag_names={TagName("work")}),
        )
        await world.execute(
            LocationLinkUpsertUseCase,
            LocationLinkUpsertArgs(owner=owner, locations_ref_ids=[location.ref_id]),
        )

    result = await _load(world, week)

    assert result.entries is not None
    (in_day,) = result.entries.schedule_event_in_day_entries
    (full_days,) = result.entries.schedule_event_full_days_entries
    for tags, at in (
        (in_day.tags, in_day.location),
        (full_days.tags, full_days.location),
    ):
        assert [str(tag.name) for tag in tags] == ["work"]
        assert at is not None
        assert at.ref_id == location.ref_id


async def test_a_stream_alone_lists_only_its_events(world: World) -> None:
    """None of the rest of the workspace."""
    week = await a_full_week(world)

    result = await _load(world, week, schedule_stream_ref_id=week.stream_ref_id)

    entries = result.entries
    assert entries is not None
    assert len(entries.schedule_event_in_day_entries) == 1
    assert len(entries.schedule_event_full_days_entries) == 1
    assert entries.big_plan_entries == []
    assert entries.vacation_entries == []


async def test_events_of_streams_not_given_are_found_if_visible(world: World) -> None:
    """The streams of the events the user can see are loaded as needed."""
    week = await a_full_week(world)
    time_event_domain, schedule_domain = await _domains(world)

    async with world.uow() as uow:
        result = await _SERVICE().load(
            uow,
            await world.workspace(),
            ADate.from_str("2026-06-15"),
            RecurringTaskPeriod.WEEKLY,
            None,
            time_event_domain,
            schedule_domain,
            {},
            crown_entity_reader=AclCrownEntityReader(uow, world.user_ref_id),
            additional_timezones=[],
            user_ref_id=world.user_ref_id,
        )

    assert result.entries is not None
    (in_day,) = result.entries.schedule_event_in_day_entries
    assert in_day.stream.ref_id == week.stream_ref_id


async def _stats(
    world: World, *, prefetched: bool, stream_ref_id: EntityId | None = None
) -> CalendarEventsStats:
    time_event_domain, schedule_domain = await _domains(world)
    schedule, _, _ = _SERVICE.compute_schedules(
        ADate.from_str("2026-06-15"), RecurringTaskPeriod.WEEKLY
    )
    service = _SERVICE()
    async with world.uow() as uow:
        full_days, in_day = (
            await service._fetch_raw_time_events(uow, time_event_domain, schedule)
            if prefetched
            else (None, None)
        )
        return await service.build_stats(
            uow,
            schedule,
            RecurringTaskPeriod.DAILY,
            time_event_domain,
            crown_entity_reader=UnrestrictedCrownEntityReader(uow),
            schedule_domain=schedule_domain,
            schedule_stream_ref_id=stream_ref_id,
            time_events_full_days=full_days,
            time_events_in_day=in_day,
        )


async def test_stats_from_rows_at_hand_are_those_from_the_store(world: World) -> None:
    """Counting what was fetched for the entries changes nothing."""
    await a_full_week(world)

    assert await _stats(world, prefetched=True) == await _stats(world, prefetched=False)


async def test_stats_of_a_stream_need_its_domain(world: World) -> None:
    """To tell its events from the others."""
    week = await a_full_week(world)
    time_event_domain, _ = await _domains(world)
    schedule = schedules.get_schedule(
        period=RecurringTaskPeriod.WEEKLY,
        right_now=ADate.from_str("2026-06-15").to_timestamp_at_start_of_day(),
        name=NOT_USED_NAME,
    )

    async with world.uow() as uow:
        with pytest.raises(InputValidationError, match="schedule_domain is required"):
            await _SERVICE().build_stats(
                uow,
                schedule,
                RecurringTaskPeriod.DAILY,
                time_event_domain,
                crown_entity_reader=UnrestrictedCrownEntityReader(uow),
                schedule_stream_ref_id=week.stream_ref_id,
            )


async def test_stats_of_a_stream_count_each_day_an_event_covers(world: World) -> None:
    """An event of two days is on two days, and an event in a day on one."""
    week = await a_full_week(world)

    stats = await _stats(world, prefetched=False, stream_ref_id=week.stream_ref_id)

    assert [d.schedule_event_full_days_cnt for d in stats.per_subperiod] == [
        0,
        1,
        1,
        0,
        0,
        0,
        0,
    ]
    assert [d.schedule_event_in_day_cnt for d in stats.per_subperiod] == [
        1,
        0,
        0,
        0,
        0,
        0,
        0,
    ]


async def test_activities_come_with_what_they_are_for(world: World) -> None:
    """Whatever kind of thing that is, and nothing of another kind with its id."""
    week = await a_full_week(world)
    [time_plan] = await time_plans_of(world)
    habit = await a_habit(world, "Run")
    chore = await a_chore(world, "Sweep")
    [habit_task] = await tasks_of(world, habit)
    await plan_inbox_tasks(world, time_plan, habit_task.ref_id)
    await plan_big_plans(world, time_plan, (await a_big_plan(world)).ref_id)
    await plan_habits(world, time_plan.ref_id, habit)
    await plan_habit_stacks(
        world, time_plan.ref_id, await a_habit_stack(world, "Morning", habit)
    )
    await plan_chores(world, time_plan.ref_id, chore)
    await plan_chore_stacks(
        world, time_plan.ref_id, await a_chore_stack(world, "Cleaning", chore)
    )
    for activity in await activities_of(world, time_plan):
        if activity.ref_id != week.time_plan_activity_ref_id:
            await a_block(
                world, "time_plan_activity_ref_id", activity.ref_id, "2026-06-18"
            )

    result = await _load(world, week)

    assert result.entries is not None
    targets = {
        entry.time_plan_activity.target: [
            target.ref_id
            for target in (
                entry.target_inbox_task,
                entry.target_big_plan,
                entry.target_todo_task,
                entry.target_habit,
                entry.target_habit_stack,
                entry.target_chore,
                entry.target_chore_stack,
            )
            if target is not None
        ]
        for entry in result.entries.time_plan_activity_entries
        if entry.time_plan_activity.target.the_type != "TodoTask"
    }
    assert len(targets) == 7
    assert all(
        ref_ids == [target.ref_id] for target, ref_ids in targets.items()
    ), targets


async def test_the_stats_of_a_stream_with_no_events_are_nothing(world: World) -> None:
    """On every day, in a workspace with no events at all."""
    empty = await a_schedule_stream(world)

    stats = await _stats(world, prefetched=False, stream_ref_id=empty)

    assert all(
        day.schedule_event_full_days_cnt == day.schedule_event_in_day_cnt == 0
        for day in stats.per_subperiod
    )


async def test_the_occasion_of_a_person_without_a_contact_is_not_shown(
    world: World,
) -> None:
    """There's no one to name it after."""
    week = await a_full_week(world)
    async with world.uow() as uow:
        occasion = await uow.get_for(Occasion).load_by_id(week.occasion_ref_id)
    await world.execute(
        ContactLinkUpsertUseCase,
        ContactLinkUpsertArgs(
            owner=EntityLink.std(NamedEntityTag.PERSON.value, occasion.person.ref_id),
            contact_names=set(),
        ),
    )

    result = await _load(world, week)

    assert result.entries is not None
    assert result.entries.person_occasion_entries == []
