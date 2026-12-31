"""Tests for loading the calendar of a period."""

import pytest
from jupiter.core.apps.calendar.testing.builders import (
    a_block,
    a_full_week,
    calendar_of,
)
from jupiter.core.apps.calendar.use_case.update_settings import (
    CalendarUpdateSettingsArgs,
    CalendarUpdateSettingsUseCase,
)
from jupiter.core.apps.schedule.sub.event_in_day.use_case.archive import (
    ScheduleEventInDayArchiveArgs,
    ScheduleEventInDayArchiveUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.time_events.testing.builders import (
    a_schedule_stream,
    an_event_in_day,
)
from jupiter.core.common.timezone import Timezone
from jupiter.core.features import WorkspaceFeature
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_week_shows_everything_in_it(world: World) -> None:
    """One entry for each thing put in the calendar."""
    week = await a_full_week(world)

    result = await calendar_of(world)

    assert result.period_start_date == ADate.from_str("2026-06-15")
    assert result.period_end_date == ADate.from_str("2026-06-21")
    assert result.prev_period_start_date == ADate.from_str("2026-06-08")
    assert result.next_period_start_date == ADate.from_str("2026-06-22")
    assert result.stats is None
    entries = result.entries
    assert entries is not None
    (in_day,) = entries.schedule_event_in_day_entries
    assert in_day.event.ref_id == week.event_in_day_ref_id
    assert in_day.stream.ref_id == week.stream_ref_id
    assert in_day.owner.ref_id == world.user_ref_id
    assert in_day.tags == []
    assert in_day.location is None
    (full_days,) = entries.schedule_event_full_days_entries
    assert full_days.event.ref_id == week.event_full_days_ref_id
    assert full_days.owner.ref_id == world.user_ref_id
    assert [e.big_plan.ref_id for e in entries.big_plan_entries] == [
        week.big_plan_ref_id
    ]
    (todo,) = entries.todo_task_entries
    assert todo.todo_task.ref_id == week.todo_task_ref_id
    assert todo.inbox_task.owner.ref_id == week.todo_task_ref_id
    assert [e.habit.ref_id for e in entries.habit_entries] == [week.habit_ref_id]
    assert [e.chore.ref_id for e in entries.chore_entries] == [week.chore_ref_id]
    (activity,) = entries.time_plan_activity_entries
    assert activity.time_plan_activity.ref_id == week.time_plan_activity_ref_id
    assert activity.target_todo_task is not None
    assert str(activity.target_todo_task.name) == "Write the report"
    assert activity.target_inbox_task is not None
    assert activity.target_inbox_task.owner.ref_id == activity.target_todo_task.ref_id
    (birthday,) = entries.person_occasion_entries
    assert birthday.occasion.ref_id == week.occasion_ref_id
    assert str(birthday.contact.name) == "Grace"
    assert [e.vacation.ref_id for e in entries.vacation_entries] == [
        week.vacation_ref_id
    ]
    (milestone,) = entries.big_plan_milestone_entries
    assert milestone.big_plan_milestone.ref_id == week.milestone_ref_id
    assert milestone.big_plan.ref_id == week.big_plan_ref_id


async def test_a_day_shows_only_what_is_in_it(world: World) -> None:
    """Tuesday has the event of whole days, the big plan and the todo task.

    Monday's event comes along too: an event in a day can last up to two days,
    so those that start in the two days before are listed, for the page to place.
    """
    week = await a_full_week(world)

    result = await calendar_of(world, "2026-06-16", RecurringTaskPeriod.DAILY)

    entries = result.entries
    assert entries is not None
    assert result.period_start_date == result.period_end_date
    assert [e.event.ref_id for e in entries.schedule_event_in_day_entries] == [
        week.event_in_day_ref_id
    ]
    assert [e.event.ref_id for e in entries.schedule_event_full_days_entries] == [
        week.event_full_days_ref_id
    ]
    assert len(entries.big_plan_entries) == 1
    assert len(entries.todo_task_entries) == 1
    assert entries.habit_entries == []
    assert entries.vacation_entries == []


async def test_a_month_is_counted_by_week_and_not_listed(world: World) -> None:
    """A longer period has stats only, when a smaller one is asked for."""
    await a_full_week(world)

    plain = await calendar_of(world, period=RecurringTaskPeriod.MONTHLY)
    by_week = await calendar_of(
        world,
        period=RecurringTaskPeriod.MONTHLY,
        stats_subperiod=RecurringTaskPeriod.WEEKLY,
    )

    assert plain.entries is None
    assert plain.stats is None
    assert by_week.entries is None
    assert by_week.stats is not None
    assert by_week.stats.subperiod == RecurringTaskPeriod.WEEKLY
    this_week = next(
        s
        for s in by_week.stats.per_subperiod
        if s.period_start_date == ADate.from_str("2026-06-15")
    )
    assert (
        this_week.schedule_event_in_day_cnt,
        this_week.schedule_event_full_days_cnt,
        this_week.big_plan_cnt,
        this_week.todo_task_cnt,
        this_week.habit_cnt,
        this_week.chore_cnt,
        this_week.time_plan_activity_cnt,
        this_week.person_birthday_cnt,
        this_week.vacation_cnt,
        this_week.big_plan_milestone_cnt,
    ) == (1, 1, 1, 1, 1, 1, 1, 1, 1, 1)
    others = [s for s in by_week.stats.per_subperiod if s is not this_week]
    assert all(s.habit_cnt == 0 and s.vacation_cnt == 0 for s in others)


async def test_a_week_is_listed_and_counted_by_day(world: World) -> None:
    """Both at once."""
    await a_full_week(world)

    result = await calendar_of(world, stats_subperiod=RecurringTaskPeriod.DAILY)

    assert result.entries is not None
    assert result.stats is not None
    assert len(result.stats.per_subperiod) == 7
    tuesday = result.stats.per_subperiod[1]
    assert tuesday.period_start_date == ADate.from_str("2026-06-16")
    assert (tuesday.big_plan_cnt, tuesday.todo_task_cnt, tuesday.habit_cnt) == (
        1,
        1,
        0,
    )


@pytest.mark.parametrize(
    ("period", "subperiod", "message"),
    [
        (RecurringTaskPeriod.DAILY, RecurringTaskPeriod.DAILY, "not allowed for daily"),
        (RecurringTaskPeriod.WEEKLY, RecurringTaskPeriod.MONTHLY, "is not smaller"),
        (RecurringTaskPeriod.WEEKLY, RecurringTaskPeriod.WEEKLY, "is not smaller"),
    ],
)
async def test_stats_are_by_a_smaller_period(
    world: World,
    period: RecurringTaskPeriod,
    subperiod: RecurringTaskPeriod,
    message: str,
) -> None:
    """A day has no smaller one."""
    with pytest.raises(InputValidationError, match=message):
        await calendar_of(world, period=period, stats_subperiod=subperiod)


async def test_an_in_day_block_just_before_the_week_is_listed_but_not_counted(
    world: World,
) -> None:
    """It may run into the week, but it is not in any of its days."""
    week = await a_full_week(world)
    await a_block(world, "habit_ref_id", week.habit_ref_id, "2026-06-14")

    result = await calendar_of(world, stats_subperiod=RecurringTaskPeriod.DAILY)

    assert result.entries is not None
    (habit,) = result.entries.habit_entries
    assert len(habit.time_events) == 2
    assert result.stats is not None
    assert sum(s.habit_cnt for s in result.stats.per_subperiod) == 1


async def test_archived_events_are_left_out(world: World) -> None:
    """Only live ones are shown."""
    week = await a_full_week(world)
    await world.execute(
        ScheduleEventInDayArchiveUseCase,
        ScheduleEventInDayArchiveArgs(ref_id=week.event_in_day_ref_id),
    )

    result = await calendar_of(world)

    assert result.entries is not None
    assert result.entries.schedule_event_in_day_entries == []


async def test_the_extra_timezones_of_the_workspace_come_along(world: World) -> None:
    """As set for the calendar."""
    await world.execute(
        CalendarUpdateSettingsUseCase,
        CalendarUpdateSettingsArgs(
            additional_timezones=UpdateAction.change_to([Timezone("Asia/Tokyo")])
        ),
    )

    result = await calendar_of(world)

    assert result.additional_timezones == [Timezone("Asia/Tokyo")]


async def test_events_in_a_stream_shared_with_me_are_shown(world: World) -> None:
    """With their owner, but nothing else of the other workspace."""
    bob = await another_user(world)
    week = await a_full_week(world)
    private_stream = await a_schedule_stream(world)
    await an_event_in_day(world, private_stream, "2026-06-16")
    await invite(
        world,
        EntityLink.std(NamedEntityTag.SCHEDULE_STREAM.value, week.stream_ref_id),
        bob,
    )

    result = await calendar_of(world, as_user=bob)

    entries = result.entries
    assert entries is not None
    (in_day,) = entries.schedule_event_in_day_entries
    assert in_day.event.ref_id == week.event_in_day_ref_id
    assert in_day.owner.ref_id == world.user_ref_id
    assert [e.event.ref_id for e in entries.schedule_event_full_days_entries] == [
        week.event_full_days_ref_id
    ]
    assert entries.big_plan_entries == []
    assert entries.todo_task_entries == []
    assert entries.vacation_entries == []


async def test_events_not_shared_with_me_are_not_shown(world: World) -> None:
    """Another user's calendar stays theirs."""
    bob = await another_user(world)
    await a_full_week(world)

    result = await calendar_of(world, as_user=bob)

    entries = result.entries
    assert entries is not None
    assert entries.schedule_event_in_day_entries == []
    assert entries.schedule_event_full_days_entries == []


async def test_it_is_not_there_without_the_schedule(world: World) -> None:
    """A workspace that turned it off has no calendar."""
    await world.set_workspace_feature(WorkspaceFeature.SCHEDULE, False)

    with pytest.raises(UnavailableForContextError):
        await calendar_of(world)
