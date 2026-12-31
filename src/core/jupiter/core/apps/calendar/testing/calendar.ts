// What a calendar shows, for a test, as the WebAPI sends it (ADR 0027):
// events of the user's own schedule stream, in day or over full days, and
// the counts of a period's events.
import type {
  ADate,
  CalendarEventsEntries,
  CalendarEventsStatsPerSubperiod,
  EntityId,
  EntityLink,
  EntityName,
  ScheduleEventFullDaysName,
  ScheduleEventInDayName,
  ScheduleFullDaysEventEntry,
  ScheduleInDayEventEntry,
  ScheduleStream,
  ScheduleStreamName,
  TimeInDay,
  Timestamp,
  UserLight,
} from "@jupiter/webapi-client";
import {
  RecurringTaskPeriod,
  ScheduleStreamColor,
  ScheduleStreamSource,
} from "@jupiter/webapi-client";

import {
  aFullDaysEvent,
  anInDayEvent,
} from "#/core/apps/schedule/testing/schedule";

const CREATED = "2026-06-01T09:00:00Z" as Timestamp;

const STREAM: ScheduleStream = {
  ref_id: "1" as EntityId,
  version: 1,
  archived: false,
  created_time: CREATED,
  last_modified_time: CREATED,
  name: "Personal" as ScheduleStreamName,
  schedule_domain_ref_id: "1",
  source: ScheduleStreamSource.USER,
  color: ScheduleStreamColor.BLUE,
};

const ADA: UserLight = {
  ref_id: "1" as EntityId,
  name: "Ada" as UserLight["name"],
  email_address: "ada@example.com" as UserLight["email_address"],
};

/** An event of the day, at a time, for some minutes. */
export function anInDayEventEntry(
  refId: string,
  name: string,
  date: string,
  startTime: string,
  durationMins: number,
): ScheduleInDayEventEntry {
  return {
    event: anInDayEvent(refId, { name: name as ScheduleEventInDayName }),
    tags: [],
    time_event: {
      ref_id: `${refId}0` as EntityId,
      version: 1,
      archived: false,
      created_time: CREATED,
      last_modified_time: CREATED,
      name: name as EntityName,
      time_event_domain_ref_id: "1",
      owner: `ScheduleEventInDay:std:${refId}` as EntityLink,
      start_date: date as ADate,
      start_time_in_day: startTime as TimeInDay,
      duration_mins: durationMins,
    },
    stream: STREAM,
    owner: ADA,
  };
}

/** An event over some days, from a date. */
export function aFullDaysEventEntry(
  refId: string,
  name: string,
  date: string,
  durationDays: number,
): ScheduleFullDaysEventEntry {
  const end = new Date(`${date}T00:00:00Z`);
  end.setUTCDate(end.getUTCDate() + durationDays);
  return {
    event: aFullDaysEvent(refId, { name: name as ScheduleEventFullDaysName }),
    tags: [],
    time_event: {
      ref_id: `${refId}0` as EntityId,
      version: 1,
      archived: false,
      created_time: CREATED,
      last_modified_time: CREATED,
      name: name as EntityName,
      time_event_domain_ref_id: "1",
      owner: `ScheduleEventFullDays:std:${refId}` as EntityLink,
      start_date: date as ADate,
      duration_days: durationDays,
      end_date: end.toISOString().slice(0, 10) as ADate,
    },
    stream: STREAM,
    owner: ADA,
  };
}

/** A calendar with the given schedule events, and nothing else. */
export function calendarEntriesOf(
  inDay: Array<ScheduleInDayEventEntry> = [],
  fullDays: Array<ScheduleFullDaysEventEntry> = [],
): CalendarEventsEntries {
  return {
    schedule_event_full_days_entries: fullDays,
    schedule_event_in_day_entries: inDay,
    big_plan_entries: [],
    todo_task_entries: [],
    habit_entries: [],
    chore_entries: [],
    time_plan_activity_entries: [],
    person_occasion_entries: [],
    vacation_entries: [],
    big_plan_milestone_entries: [],
  };
}

/** The counts of a subperiod's events: none, unless the test says. */
export function someCalendarStats(
  period: RecurringTaskPeriod,
  periodStartDate: string,
  overrides: Partial<CalendarEventsStatsPerSubperiod> = {},
): CalendarEventsStatsPerSubperiod {
  return {
    period,
    period_start_date: periodStartDate as ADate,
    schedule_event_full_days_cnt: 0,
    schedule_event_in_day_cnt: 0,
    big_plan_cnt: 0,
    todo_task_cnt: 0,
    habit_cnt: 0,
    chore_cnt: 0,
    time_plan_activity_cnt: 0,
    person_birthday_cnt: 0,
    vacation_cnt: 0,
    big_plan_milestone_cnt: 0,
    ...overrides,
  };
}

/** The counts for every day of a month, from its first. */
export function dailyStatsOfMonth(
  monthStart: string,
  days: number,
): Array<CalendarEventsStatsPerSubperiod> {
  return Array.from({ length: days }, (_, i) => {
    const day = new Date(`${monthStart}T00:00:00Z`);
    day.setUTCDate(day.getUTCDate() + i);
    return someCalendarStats(
      RecurringTaskPeriod.DAILY,
      day.toISOString().slice(0, 10),
    );
  });
}
