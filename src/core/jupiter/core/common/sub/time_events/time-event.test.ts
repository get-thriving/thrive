import type {
  CalendarEventsEntries,
  Contact,
  Occasion,
  TimeEventInDayBlock,
  Timezone,
} from "@jupiter/webapi-client";
import { OccasionKind, RecurringTaskPeriod } from "@jupiter/webapi-client";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { calendarEntriesOf } from "#/core/apps/calendar/testing/calendar";
import { aFullDaysBlock } from "#/core/common/sub/time_events/testing/full-days-entry";
import { anInDayBlock } from "#/core/common/sub/time_events/testing/in-day-entry";
import type {
  CombinedTimeEventFullDaysEntry,
  CombinedTimeEventInDayEntry,
} from "#/core/common/sub/time_events/time-event";
import {
  buildNearbyTimeEventInDayEntriesMap,
  calendarPxHeightToMinutes,
  calendarTimeEventInDayBufferToRems,
  calendarTimeEventInDayDurationToRems,
  calendarTimeEventInDayStartMinutesToRems,
  clipTimeEventFullDaysNameToWhatFits,
  clipTimeEventInDayNameToWhatFits,
  combinedTimeEventFullDayEntryPartionByDay,
  combinedTimeEventInDayEntryPartionByDay,
  combineTimeEventFullDaysEntries,
  combineTimeEventInDayEntries,
  isTimeEventInDayBlockEditable,
  monthToQuarter,
  occasionTimeEventName,
  parseTimeEventBufferMins,
  scheduleTimeEventInDayDurationToRems,
  sortBirthdayTimeEventsNaturally,
  sortInboxTaskTimeEventsNaturally,
  statsSubperiodForPeriod,
  timeEventInDayBlockOwnerTheType,
  timeEventInDayBlockParamsToTimezone,
  timeEventInDayBlockParamsToUtc,
  timeEventInDayBuffersLabel,
  buildTimeBlockOffsetsMap,
  calculateEndTimeForTimeEvent,
  calculateStartTimeForTimeEvent,
  findNearbyTimeEventInDayEntries,
  sortTimeEventInDayByStartTimeAndEndTime,
  splitTimeEventInDayEntryIntoPerDayEntries,
} from "#/core/common/sub/time_events/time-event";

const A_DAY = "2026-09-21";

function block(
  refId: string,
  startTimeInDay: string,
  durationMins: number,
  startDate: string = A_DAY,
): TimeEventInDayBlock {
  return {
    ref_id: refId,
    version: 1,
    archived: false,
    owner: `ScheduleEventInDay:std:${refId}`,
    start_date: startDate,
    start_time_in_day: startTimeInDay,
    duration_mins: durationMins,
  } as unknown as TimeEventInDayBlock;
}

function entry(
  refId: string,
  startTimeInDay: string,
  durationMins: number,
  startDate: string = A_DAY,
): CombinedTimeEventInDayEntry {
  const timeEvent = block(refId, startTimeInDay, durationMins, startDate);
  return {
    time_event_in_tz: timeEvent,
    entry: { time_event: timeEvent },
  } as unknown as CombinedTimeEventInDayEntry;
}

function refIds(entries: Array<CombinedTimeEventInDayEntry>): Array<string> {
  return entries.map((one) => one.time_event_in_tz.ref_id);
}

const startOfDay = DateTime.fromISO(`${A_DAY}T00:00:00`, { zone: "UTC" });

describe("calculateStartTimeForTimeEvent", () => {
  it("reads the block's own date and time", () => {
    const startTime = calculateStartTimeForTimeEvent(block("1", "08:30", 60));
    expect(startTime.toISO()).toEqual("2026-09-21T08:30:00.000Z");
    expect(
      calculateEndTimeForTimeEvent(block("1", "08:30", 60)).toISO(),
    ).toEqual("2026-09-21T09:30:00.000Z");
  });

  it("gives the same answer every time it's asked", () => {
    expect(
      calculateStartTimeForTimeEvent(block("1", "08:30", 60)).toMillis(),
    ).toEqual(
      calculateStartTimeForTimeEvent(block("2", "08:30", 15)).toMillis(),
    );
  });

  it("refuses a block whose time isn't a time", () => {
    expect(() =>
      calculateStartTimeForTimeEvent(block("1", "not-a-time", 60)),
    ).toThrow();
  });
});

describe("sortTimeEventInDayByStartTimeAndEndTime", () => {
  it("goes by start time", () => {
    const sorted = sortTimeEventInDayByStartTimeAndEndTime([
      entry("late", "14:00", 30),
      entry("early", "08:00", 30),
      entry("middle", "11:00", 30),
    ]);
    expect(refIds(sorted)).toEqual(["early", "middle", "late"]);
  });

  it("puts the shorter of two events starting together first", () => {
    const sorted = sortTimeEventInDayByStartTimeAndEndTime([
      entry("long", "09:00", 120),
      entry("short", "09:00", 30),
    ]);
    expect(refIds(sorted)).toEqual(["short", "long"]);
  });
});

describe("findNearbyTimeEventInDayEntries", () => {
  const entries = [
    entry("morning", "08:00", 60),
    entry("overlapping", "08:30", 60),
    entry("just-after", "09:20", 30),
    entry("touching-the-window", "10:00", 30),
    entry("afternoon", "15:00", 60),
  ];

  it("takes in what overlaps the event and what's within half an hour of it", () => {
    const nearby = findNearbyTimeEventInDayEntries(entries, entries[0]);
    expect(refIds(nearby)).toEqual(["morning", "overlapping", "just-after"]);
  });

  it("leaves out an event merely touching the end of the window", () => {
    const nearby = findNearbyTimeEventInDayEntries(entries, entries[1]);
    expect(refIds(nearby)).not.toContain("touching-the-window");
  });

  it("holds an event that has nothing around it on its own", () => {
    const nearby = findNearbyTimeEventInDayEntries(entries, entries[4]);
    expect(refIds(nearby)).toEqual(["afternoon"]);
  });

  it("says the same as working the whole day out at once", () => {
    const nearbyMap = buildNearbyTimeEventInDayEntriesMap(entries);
    for (const one of entries) {
      expect(refIds(nearbyMap.get(one.time_event_in_tz.ref_id) ?? [])).toEqual(
        refIds(findNearbyTimeEventInDayEntries(entries, one)),
      );
    }
  });
});

describe("buildTimeBlockOffsetsMap", () => {
  it("leaves an event that stands alone in the first lane", () => {
    const layouts = buildTimeBlockOffsetsMap(
      [entry("alone", "08:00", 60)],
      startOfDay,
    );
    expect(layouts.get("alone")).toEqual({ offset: 0, columns: 1 });
  });

  it("moves overlapping events into lanes of their own", () => {
    const layouts = buildTimeBlockOffsetsMap(
      [entry("first", "08:00", 60), entry("second", "08:15", 60)],
      startOfDay,
    );
    expect(layouts.get("first")).toEqual({ offset: 0, columns: 2 });
    expect(layouts.get("second")).toEqual({ offset: 1, columns: 2 });
  });

  it("puts an event back in the first lane once the one before it is done", () => {
    const layouts = buildTimeBlockOffsetsMap(
      [entry("first", "08:00", 60), entry("later", "10:00", 60)],
      startOfDay,
    );
    expect(layouts.get("first")).toEqual({ offset: 0, columns: 1 });
    expect(layouts.get("later")).toEqual({ offset: 0, columns: 1 });
  });

  it("piles everything past the fifth lane onto the last one", () => {
    const entries = [
      entry("1", "08:00", 60),
      entry("2", "08:00", 60),
      entry("3", "08:00", 60),
      entry("4", "08:00", 60),
      entry("5", "08:00", 60),
      entry("6", "08:00", 60),
    ];
    const layouts = buildTimeBlockOffsetsMap(entries, startOfDay);
    expect(layouts.get("5")?.offset).toEqual(4);
    expect(layouts.get("6")?.offset).toEqual(4);
    expect(layouts.get("1")?.columns).toEqual(5);
  });

  it("copes with an event running to the end of the day", () => {
    const layouts = buildTimeBlockOffsetsMap(
      [entry("late", "23:30", 29)],
      startOfDay,
    );
    expect(layouts.get("late")).toEqual({ offset: 0, columns: 1 });
  });

  it("copes with an event belonging to another day", () => {
    const layouts = buildTimeBlockOffsetsMap(
      [entry("elsewhere", "08:00", 60, "2026-09-22")],
      startOfDay,
    );
    expect(layouts.get("elsewhere")).toEqual({ offset: 0, columns: 1 });
  });
});

describe("splitTimeEventInDayEntryIntoPerDayEntries", () => {
  it("leaves an event inside its day whole", () => {
    const wholeDay = entry("inside", "08:00", 60);
    const split = splitTimeEventInDayEntryIntoPerDayEntries(wholeDay);
    expect(split.day1).toBe(wholeDay);
    expect(split.day2).toBeUndefined();
    expect(split.day3).toBeUndefined();
  });

  it("leaves an event ending on the stroke of midnight whole", () => {
    const untilMidnight = entry("until-midnight", "23:00", 59);
    const split = splitTimeEventInDayEntryIntoPerDayEntries(untilMidnight);
    expect(split.day1).toBe(untilMidnight);
    expect(split.day2).toBeUndefined();
  });

  it("cuts an event running past midnight in two", () => {
    const split = splitTimeEventInDayEntryIntoPerDayEntries(
      entry("overnight", "23:00", 120),
    );
    expect(split.day1.time_event_in_tz.start_date).toEqual(A_DAY);
    expect(split.day1.split_from?.is_continuation).toEqual(false);
    expect(split.day2?.time_event_in_tz.start_date).toEqual("2026-09-22");
    expect(split.day2?.time_event_in_tz.start_time_in_day).toEqual("00:00");
    expect(split.day2?.time_event_in_tz.duration_mins).toEqual(60);
    expect(split.day2?.split_from?.is_continuation).toEqual(true);
  });

  it("cuts an event running over a whole day in three", () => {
    const split = splitTimeEventInDayEntryIntoPerDayEntries(
      entry("two-nights", "23:00", 60 * 26),
    );
    expect(split.day2?.time_event_in_tz.start_date).toEqual("2026-09-22");
    expect(split.day2?.time_event_in_tz.duration_mins).toEqual(24 * 60);
    expect(split.day3?.time_event_in_tz.start_date).toEqual("2026-09-23");
    expect(split.day3?.time_event_in_tz.duration_mins).toEqual(60);
  });
});

describe("occasionTimeEventName", () => {
  const block = aFullDaysBlock({ start_date: "2026-03-14" as never });
  const contact = { name: "Ada" } as Contact;

  it.each([
    [OccasionKind.BIRTHDAY, "Ada's Birthday on '26'"],
    [OccasionKind.ANNIVERSARY, "Ada's Anniversary for Wedding on '26'"],
    [OccasionKind.HOLIDAY, "Ada's Wedding holidays on '26'"],
    [OccasionKind.OTHER, "Ada's Wedding on '26'"],
  ])("names a %s by whose it is and its year", (kind, name) => {
    const occasion = { kind, name: "Wedding" } as Occasion;
    expect(occasionTimeEventName(block, contact, occasion)).toBe(name);
  });
});

function fullDays(
  refId: string,
  owner: string,
  startDate: string,
  durationDays = 1,
): CombinedTimeEventFullDaysEntry {
  const timeEvent = aFullDaysBlock({
    ref_id: refId as never,
    owner: owner as never,
    start_date: startDate as never,
    duration_days: durationDays,
  });
  return {
    time_event: timeEvent,
    entry: {},
  } as unknown as CombinedTimeEventFullDaysEntry;
}

describe("sortBirthdayTimeEventsNaturally", () => {
  it("goes by the day, leaving what it was given as it was", () => {
    const given = [
      fullDays("2", "Occasion:std:2", "2026-06-20"),
      fullDays("1", "Occasion:std:1", "2026-06-02"),
    ];

    const sorted = sortBirthdayTimeEventsNaturally(given);

    expect(sorted.map((one) => one.time_event.ref_id)).toEqual(["1", "2"]);
    expect(given[0].time_event.ref_id).toBe("2");
  });
});

describe("sortInboxTaskTimeEventsNaturally", () => {
  it("goes by the start time", () => {
    const sorted = sortInboxTaskTimeEventsNaturally([
      entry("2", "14:00", 30),
      entry("1", "08:00", 30),
    ]);

    expect(refIds(sorted)).toEqual(["1", "2"]);
  });
});

describe("what owns an in-day block", () => {
  it("is the kind its owner link names", () => {
    expect(
      timeEventInDayBlockOwnerTheType({ owner: "Habit:std:3" as never }),
    ).toBe("Habit");
  });

  it.each([
    ["BigPlan:std:1", true],
    ["TodoTask:std:1", true],
    ["Habit:std:1", true],
    ["Chore:std:1", true],
    ["TimePlanActivity:std:1", true],
    ["ScheduleEventInDay:std:1", false],
  ])("lets a block of %s be changed where it is: %s", (owner, editable) => {
    expect(isTimeEventInDayBlockEditable(owner)).toBe(editable);
  });
});

describe("the buffers around an in-day event", () => {
  it.each([
    [5, 10, "+5m before, +10m after"],
    [5, null, "+5m before"],
    [null, 10, "+10m after"],
    [null, null, undefined],
  ])("before %s and after %s read %s", (before, after, label) => {
    expect(
      timeEventInDayBuffersLabel({
        buffer_before_mins: before,
        buffer_after_mins: after,
      }),
    ).toBe(label);
  });

  it.each([
    [undefined, null],
    ["  ", null],
    ["soon", null],
    ["15", 15],
  ])("reads %j from a form as %s", (raw, mins) => {
    expect(parseTimeEventBufferMins(raw)).toBe(mins);
  });
});

describe("moving an in-day block between timezones", () => {
  const BUCHAREST = "Europe/Bucharest" as Timezone;

  it("goes to UTC and back", () => {
    const utc = timeEventInDayBlockParamsToUtc(
      { startDate: "2026-06-15" as never, startTimeInDay: "01:30" as never },
      BUCHAREST,
    );
    expect(utc).toEqual({ startDate: "2026-06-14", startTimeInDay: "22:30" });

    expect(timeEventInDayBlockParamsToTimezone(utc, BUCHAREST)).toEqual({
      startDate: "2026-06-15",
      startTimeInDay: "01:30",
    });
  });

  it("leaves a block with no time yet as it is, for the WebAPI to refuse", () => {
    const noTime = {
      startDate: "2026-06-15" as never,
      startTimeInDay: undefined,
    };

    expect(timeEventInDayBlockParamsToUtc(noTime, BUCHAREST)).toBe(noTime);
    expect(timeEventInDayBlockParamsToTimezone(noTime, BUCHAREST)).toBe(noTime);
  });

  it("refuses a time that is not one", () => {
    const bad = {
      startDate: "2026-06-15" as never,
      startTimeInDay: "25:00" as never,
    };

    expect(() => timeEventInDayBlockParamsToUtc(bad, BUCHAREST)).toThrow(
      "Invalid start time: 2026-06-15T25:00",
    );
    expect(() => timeEventInDayBlockParamsToTimezone(bad, BUCHAREST)).toThrow(
      "Invalid start time: 2026-06-15T25:00",
    );
  });

  it("refuses a timezone that is not one", () => {
    expect(() =>
      timeEventInDayBlockParamsToTimezone(
        { startDate: "2026-06-15" as never, startTimeInDay: "09:00" as never },
        "Nowhere/Atall" as Timezone,
      ),
    ).toThrow("Invalid start time: 2026-06-15T09:00");
  });
});

describe("how big an in-day event is drawn", () => {
  it("starts a rem for every quarter hour, from the hour shown first", () => {
    expect(calendarTimeEventInDayStartMinutesToRems(9 * 60, 8)).toBe("4rem");
    expect(calendarTimeEventInDayStartMinutesToRems(7 * 60, 8)).toBeUndefined();
  });

  it("turns a drag back into quarter hours", () => {
    expect(calendarPxHeightToMinutes(70, 16)).toBe(60);
  });

  it("lasts a rem a quarter hour, cut at midnight", () => {
    expect(calendarTimeEventInDayDurationToRems(9 * 60, 60)).toBe("4rem");
    expect(calendarTimeEventInDayDurationToRems(23 * 60 + 30, 120)).toBe(
      "2rem",
    );
  });

  it("draws a buffer to its true size", () => {
    expect(calendarTimeEventInDayBufferToRems(5)).toBe(`${5 / 15}rem`);
  });

  it("takes half a rem a half hour in the schedule, and half a rem more", () => {
    expect(scheduleTimeEventInDayDurationToRems(60)).toBe("2.5rem");
  });
});

describe("fitting an event's name in its box", () => {
  it("keeps a full-days name that fits, and cuts one that does not", () => {
    expect(clipTimeEventFullDaysNameToWhatFits("Conference", 10, 1000)).toBe(
      "Conference",
    );
    expect(
      clipTimeEventFullDaysNameToWhatFits("A very long conference", 10, 40),
    ).toMatch(/^A.* \.\.\.$/u);
  });

  it("gives an in-day name its times when there is room, and its start alone when not", () => {
    const start = DateTime.fromISO("2026-06-15T09:00:00Z", { zone: "UTC" });
    const end = start.plus({ minutes: 60 });

    expect(
      clipTimeEventInDayNameToWhatFits(start, end, "Dentist", 10, 1000, 60),
    ).toBe("[09:00 - 10:00] Dentist");
    expect(
      clipTimeEventInDayNameToWhatFits(
        start,
        end,
        "Dentist appointment",
        10,
        50,
        60,
      ),
    ).toMatch(/^\[09:00\] Den.* \.\.\.$/u);
  });
});

describe("gathering the calendar's events", () => {
  it("has nothing while the calendar is loading", () => {
    expect(combineTimeEventFullDaysEntries(undefined)).toEqual([]);
    expect(combineTimeEventInDayEntries(undefined, "UTC" as Timezone)).toEqual(
      [],
    );
  });

  it("takes the full-days events of every kind", () => {
    const event = (owner: string) => ({
      time_event: aFullDaysBlock({ owner: owner as never }),
    });
    const entries = {
      ...calendarEntriesOf(),
      schedule_event_full_days_entries: [event("ScheduleEventFullDays:std:1")],
      person_occasion_entries: [
        {
          occasion_time_event: aFullDaysBlock({
            owner: "Occasion:std:2" as never,
          }),
        },
      ],
      vacation_entries: [event("Vacation:std:3")],
      big_plan_milestone_entries: [event("BigPlanMilestone:std:4")],
    } as unknown as CalendarEventsEntries;

    expect(
      combineTimeEventFullDaysEntries(entries).map(
        (one) => one.time_event.owner,
      ),
    ).toEqual([
      "ScheduleEventFullDays:std:1",
      "Occasion:std:2",
      "Vacation:std:3",
      "BigPlanMilestone:std:4",
    ]);
  });

  it("takes the in-day events of every kind, in the timezone looked at", () => {
    const blocks = (owner: string) => ({
      time_events: [anInDayBlock({ owner: owner as never })],
    });
    const entries = {
      ...calendarEntriesOf(),
      schedule_event_in_day_entries: [
        {
          time_event: anInDayBlock({
            owner: "ScheduleEventInDay:std:1" as never,
          }),
        },
      ],
      big_plan_entries: [blocks("BigPlan:std:2")],
      todo_task_entries: [blocks("TodoTask:std:3")],
      habit_entries: [blocks("Habit:std:4")],
      chore_entries: [blocks("Chore:std:5")],
      time_plan_activity_entries: [blocks("TimePlanActivity:std:6")],
    } as unknown as CalendarEventsEntries;

    const combined = combineTimeEventInDayEntries(
      entries,
      "Europe/Bucharest" as Timezone,
    );

    expect(combined.map((one) => one.time_event_in_tz.owner)).toEqual([
      "ScheduleEventInDay:std:1",
      "BigPlan:std:2",
      "TodoTask:std:3",
      "Habit:std:4",
      "Chore:std:5",
      "TimePlanActivity:std:6",
    ]);
    // 09:30 in UTC is 12:30 in Bucharest in June.
    expect(combined[0].time_event_in_tz.start_time_in_day).toBe("12:30");
  });
});

describe("the events of each day", () => {
  it("puts a full-days event on every day it covers, vacations first and then by day", () => {
    const partition = combinedTimeEventFullDayEntryPartionByDay([
      fullDays("1", "ScheduleEventFullDays:std:1", "2026-06-15", 2),
      fullDays("2", "Vacation:std:2", "2026-06-16"),
      fullDays("3", "ScheduleEventFullDays:std:3", "2026-06-14", 3),
    ]);

    expect(Object.keys(partition).sort()).toEqual([
      "2026-06-14",
      "2026-06-15",
      "2026-06-16",
    ]);
    expect(partition["2026-06-16"].map((one) => one.time_event.ref_id)).toEqual(
      ["2", "3", "1"],
    );
  });

  it("puts each piece of an in-day event on its own day, each day by start", () => {
    const partition = combinedTimeEventInDayEntryPartionByDay([
      entry("1", "23:00", 120),
      entry("2", "08:00", 30, "2026-09-22"),
      entry("3", "07:00", 30),
    ]);

    expect(refIds(partition[A_DAY])).toEqual(["3", "1"]);
    expect(refIds(partition["2026-09-22"])).toEqual(["1", "2"]);
  });
});

describe("statsSubperiodForPeriod", () => {
  it.each([
    [RecurringTaskPeriod.DAILY, null],
    [RecurringTaskPeriod.WEEKLY, RecurringTaskPeriod.DAILY],
    [RecurringTaskPeriod.MONTHLY, RecurringTaskPeriod.DAILY],
    [RecurringTaskPeriod.QUARTERLY, RecurringTaskPeriod.WEEKLY],
    [RecurringTaskPeriod.YEARLY, RecurringTaskPeriod.MONTHLY],
  ])("counts a %s period by %s", (period, subperiod) => {
    expect(statsSubperiodForPeriod(period)).toBe(subperiod);
  });
});

describe("monthToQuarter", () => {
  it.each([
    [1, "Q1"],
    [3, "Q1"],
    [4, "Q2"],
    [6, "Q2"],
    [7, "Q3"],
    [9, "Q3"],
    [10, "Q4"],
    [12, "Q4"],
  ])("puts month %s in %s", (month, quarter) => {
    expect(monthToQuarter(month)).toBe(quarter);
  });

  it("refuses a month that is not one", () => {
    expect(() => monthToQuarter(13)).toThrow("Unexpected month");
  });
});
