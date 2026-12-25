import type {
  CalendarEventsEntries,
  EntityLink,
  TimeEventInDayBlock,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { calendarEventLinkKey } from "#/core/apps/calendar/component/calendar-navigation";
import { activityRefIdByCalendarEvent } from "#/core/apps/time_plans/calendar-event";
import { anActivity } from "#/core/apps/time_plans/testing/activity";

function block(refId: string, owner: string): TimeEventInDayBlock {
  return { ref_id: refId, owner: owner as EntityLink } as TimeEventInDayBlock;
}

function events(...refIds: string[]) {
  return refIds.map((refId) => block(refId, "Other:std:0"));
}

function key(refId: string): string {
  return calendarEventLinkKey("time-event-in-day-block", refId);
}

const ACTIVITIES = [
  anActivity("a-todo", "TodoTask:std:1"),
  anActivity("a-plan", "BigPlan:std:2"),
  anActivity("a-habit", "Habit:std:3"),
  anActivity("a-chore", "Chore:std:4"),
  anActivity("a-own", "InboxTask:std:5"),
];

const ENTRIES = {
  time_plan_activity_entries: [
    { time_plan_activity: { ref_id: "a-own" }, time_events: events("e-own") },
    { time_plan_activity: { ref_id: "elsewhere" }, time_events: events("e-x") },
  ],
  todo_task_entries: [
    { todo_task: { ref_id: "1" }, time_events: events("e-todo") },
    { todo_task: { ref_id: "99" }, time_events: events("e-other-todo") },
  ],
  big_plan_entries: [
    { big_plan: { ref_id: "2" }, time_events: events("e-plan") },
    { big_plan: { ref_id: "98" }, time_events: events("e-other-plan") },
  ],
  habit_entries: [
    { habit: { ref_id: "3" }, time_events: events("e-habit") },
    { habit: { ref_id: "97" }, time_events: events("e-other-habit") },
  ],
  chore_entries: [
    { chore: { ref_id: "4" }, time_events: events("e-chore") },
    { chore: { ref_id: "96" }, time_events: events("e-other-chore") },
  ],
} as unknown as CalendarEventsEntries;

describe("activityRefIdByCalendarEvent", () => {
  it("opens the activity an event belongs to, through its target too", () => {
    const byEvent = activityRefIdByCalendarEvent(ACTIVITIES, ENTRIES, [
      block("b-1", "TimePlanActivity:std:a-todo"),
      block("b-2", "TimePlanActivity:std:not-here"),
    ]);

    expect(Object.fromEntries(byEvent)).toEqual({
      [key("b-1")]: "a-todo",
      [key("e-own")]: "a-own",
      [key("e-todo")]: "a-todo",
      [key("e-plan")]: "a-plan",
      [key("e-habit")]: "a-habit",
      [key("e-chore")]: "a-chore",
    });
  });

  it("has only the activities' own blocks before the calendar loads", () => {
    const byEvent = activityRefIdByCalendarEvent(ACTIVITIES, undefined, [
      block("b-1", "TimePlanActivity:std:a-habit"),
    ]);

    expect(Object.fromEntries(byEvent)).toEqual({ [key("b-1")]: "a-habit" });
  });
});
