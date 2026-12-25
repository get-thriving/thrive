import type { ADate, TimePlan } from "@jupiter/webapi-client";
import { RecurringTaskPeriod, WorkspaceFeature } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  defaultTimePlanViewMode,
  parseTimePlanViewMode,
  resolveTimePlanViewMode,
  TIME_PLAN_VIEW_PARAM,
  timePlanFocusedCalendarDate,
  timePlanPathIsAddingTimeEvent,
  timePlanThreeDayCalendarDates,
  timePlanViewFromQuery,
  TimePlanViewMode,
  timePlanViewModeIsAllowed,
  timePlanViewModeIsCalendar,
  timePlanViewModeIsSchedule,
  timePlanViewModeIsThreeDays,
  timePlanViewModeShowsEvents,
  withTimePlanDisplay,
  withTimePlanView,
} from "#/core/apps/time_plans/view-mode";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const ALL = Object.values(TimePlanViewMode);
const WORKSPACE = aWorkspace();

function plan(period: RecurringTaskPeriod): TimePlan {
  return { period } as TimePlan;
}

function d(text: string): ADate {
  return text as ADate;
}

function allowedFor(timePlan: TimePlan, workspace = WORKSPACE) {
  return ALL.filter((viewMode) =>
    timePlanViewModeIsAllowed(viewMode, workspace, timePlan),
  );
}

// The week of Monday 15 June 2026.
const MONDAY = d("2026-06-15");
const SUNDAY = d("2026-06-21");

describe("the kinds of view", () => {
  it("reads a view it knows, and nothing else", () => {
    expect(parseTimePlanViewMode("calendar-3-days")).toBe(
      TimePlanViewMode.CALENDAR_3_DAYS,
    );
    expect(parseTimePlanViewMode("gantt")).toBeUndefined();
    expect(parseTimePlanViewMode(null)).toBeUndefined();
  });

  it("tells calendars, schedules and three day views apart", () => {
    expect(ALL.filter(timePlanViewModeIsCalendar)).toEqual([
      TimePlanViewMode.CALENDAR,
      TimePlanViewMode.CALENDAR_3_DAYS,
    ]);
    expect(ALL.filter(timePlanViewModeIsSchedule)).toEqual([
      TimePlanViewMode.SCHEDULE_DAY,
      TimePlanViewMode.SCHEDULE_3_DAYS,
    ]);
    expect(ALL.filter(timePlanViewModeShowsEvents)).toEqual([
      TimePlanViewMode.CALENDAR,
      TimePlanViewMode.CALENDAR_3_DAYS,
      TimePlanViewMode.SCHEDULE_DAY,
      TimePlanViewMode.SCHEDULE_3_DAYS,
    ]);
    expect(ALL.filter(timePlanViewModeIsThreeDays)).toEqual([
      TimePlanViewMode.CALENDAR_3_DAYS,
      TimePlanViewMode.SCHEDULE_3_DAYS,
    ]);
  });
});

describe("which views a plan offers", () => {
  it("offers every view for a week, but three days only there", () => {
    expect(allowedFor(plan(RecurringTaskPeriod.WEEKLY))).toEqual(ALL);
    expect(allowedFor(plan(RecurringTaskPeriod.DAILY))).toEqual(
      ALL.filter((viewMode) => !timePlanViewModeIsThreeDays(viewMode)),
    );
  });

  it("offers only the list and the timeline from a month up", () => {
    expect(allowedFor(plan(RecurringTaskPeriod.MONTHLY))).toEqual([
      TimePlanViewMode.LIST,
      TimePlanViewMode.TIMELINE,
    ]);
  });

  it("offers no calendar or schedule without the schedule", () => {
    expect(
      allowedFor(
        plan(RecurringTaskPeriod.WEEKLY),
        aWorkspace([WorkspaceFeature.SCHEDULE]),
      ),
    ).toEqual([
      TimePlanViewMode.KANBAN_BY_EISEN,
      TimePlanViewMode.KANBAN,
      TimePlanViewMode.LIST,
      TimePlanViewMode.TIMELINE,
    ]);
  });

  it("shows longer plans on a timeline by default, with the life plan", () => {
    expect(
      [
        RecurringTaskPeriod.DAILY,
        RecurringTaskPeriod.WEEKLY,
        RecurringTaskPeriod.MONTHLY,
        RecurringTaskPeriod.QUARTERLY,
        RecurringTaskPeriod.YEARLY,
      ].map((period) => defaultTimePlanViewMode(WORKSPACE, plan(period))),
    ).toEqual([
      TimePlanViewMode.LIST,
      TimePlanViewMode.LIST,
      TimePlanViewMode.LIST,
      TimePlanViewMode.TIMELINE,
      TimePlanViewMode.TIMELINE,
    ]);
    expect(
      defaultTimePlanViewMode(
        aWorkspace([WorkspaceFeature.LIFE_PLAN]),
        plan(RecurringTaskPeriod.YEARLY),
      ),
    ).toBe(TimePlanViewMode.LIST);
  });

  it("uses the view the URL asks for when it is on offer", () => {
    const monthly = plan(RecurringTaskPeriod.MONTHLY);

    expect(resolveTimePlanViewMode("timeline", WORKSPACE, monthly)).toBe(
      TimePlanViewMode.TIMELINE,
    );
    expect(resolveTimePlanViewMode("kanban", WORKSPACE, monthly)).toBe(
      TimePlanViewMode.LIST,
    );
    expect(resolveTimePlanViewMode(undefined, WORKSPACE, monthly)).toBe(
      TimePlanViewMode.LIST,
    );
  });
});

describe("the days a view shows", () => {
  it("shows today and the two days after it", () => {
    expect(
      timePlanThreeDayCalendarDates(d("2026-06-16"), MONDAY, SUNDAY),
    ).toEqual(["2026-06-16", "2026-06-17", "2026-06-18"]);
  });

  it("slides back to the week's last three days near its end, or after it", () => {
    const lastThree = ["2026-06-19", "2026-06-20", "2026-06-21"];

    expect(
      timePlanThreeDayCalendarDates(d("2026-06-20"), MONDAY, SUNDAY),
    ).toEqual(lastThree);
    expect(
      timePlanThreeDayCalendarDates(d("2026-07-01"), MONDAY, SUNDAY),
    ).toEqual(lastThree);
  });

  it("opens a week that has not started on its first three days", () => {
    expect(
      timePlanThreeDayCalendarDates(d("2026-06-01"), MONDAY, SUNDAY),
    ).toEqual(["2026-06-15", "2026-06-16", "2026-06-17"]);
  });

  it("stays inside a period shorter than three days", () => {
    expect(
      timePlanThreeDayCalendarDates(MONDAY, MONDAY, d("2026-06-16")),
    ).toEqual(["2026-06-15", "2026-06-16"]);
  });

  it("focuses today, or the nearest end of the period", () => {
    expect(timePlanFocusedCalendarDate(d("2026-06-17"), MONDAY, SUNDAY)).toBe(
      "2026-06-17",
    );
    expect(timePlanFocusedCalendarDate(d("2026-06-01"), MONDAY, SUNDAY)).toBe(
      MONDAY,
    );
    expect(timePlanFocusedCalendarDate(d("2026-07-01"), MONDAY, SUNDAY)).toBe(
      SUNDAY,
    );
  });
});

describe("links that keep the view", () => {
  const view = encodeURIComponent(TIME_PLAN_VIEW_PARAM);
  const grouping = encodeURIComponent("time-plan[grouping]");

  it("tacks the view and grouping onto a path", () => {
    expect(withTimePlanView("/plan", "list")).toBe(`/plan?${view}=list`);
    expect(withTimePlanView("/plan?x=1", "list", "by-aspect")).toBe(
      `/plan?x=1&${view}=list&${grouping}=by-aspect`,
    );
    expect(withTimePlanView("/plan", undefined, "")).toBe("/plan");
  });

  it("copies the time plan's filters from a query, and nothing else", () => {
    const query = new URLSearchParams();
    query.set(TIME_PLAN_VIEW_PARAM, "kanban");
    query.set("time-plan[grouping]", "merged");
    query.set("time-plan[eisen]", "urgent");
    query.set("calendar[view]", "month");
    query.set("other", "1");

    expect(withTimePlanView("/plan", query)).toBe(
      `/plan?${view}=kanban&${grouping}=merged&${encodeURIComponent("time-plan[eisen]")}=urgent`,
    );
    expect(withTimePlanDisplay("/plan", new URLSearchParams())).toBe("/plan");
    expect(timePlanViewFromQuery(query)).toBe("kanban");
    expect(timePlanViewFromQuery(new URLSearchParams())).toBeUndefined();
  });

  it("knows the leaves that add a time event", () => {
    expect(
      timePlanPathIsAddingTimeEvent("/plans/1/new-schedule-event-in-day"),
    ).toBe(true);
    expect(
      timePlanPathIsAddingTimeEvent("/plans/1/new-activity-time-event"),
    ).toBe(true);
    expect(timePlanPathIsAddingTimeEvent("/plans/1/activities/2")).toBe(false);
  });
});
