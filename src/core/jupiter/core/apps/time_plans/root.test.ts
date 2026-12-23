import type { ADate, TimePlan } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  findTimePlansThatAreActive,
  sortTimePlansNaturally,
  timePlanAllowsBigPlans,
  timePlanAllowsCalendarView,
  timePlanAllowsInboxTasks,
  timePlanAllowsKanbanViews,
  timePlanShowsBigPlanProgress,
  timePlanShowsTimeAndEffort,
} from "#/core/apps/time_plans/root";

const ALL = [
  RecurringTaskPeriod.DAILY,
  RecurringTaskPeriod.WEEKLY,
  RecurringTaskPeriod.MONTHLY,
  RecurringTaskPeriod.QUARTERLY,
  RecurringTaskPeriod.YEARLY,
];

function plan(
  name: string,
  period: RecurringTaskPeriod,
  rightNow: string,
  extra: Partial<TimePlan> = {},
): TimePlan {
  return {
    name,
    period,
    right_now: rightNow as ADate,
    start_date: rightNow as ADate,
    end_date: rightNow as ADate,
    archived: false,
    ...extra,
  } as unknown as TimePlan;
}

function periodsWhere(check: (timePlan: TimePlan) => boolean) {
  return ALL.filter((period) => check(plan("p", period, "2026-06-15")));
}

describe("what a time plan shows", () => {
  it("shows tasks, boards, the calendar and effort for days and weeks", () => {
    const short = [RecurringTaskPeriod.DAILY, RecurringTaskPeriod.WEEKLY];

    expect(periodsWhere(timePlanAllowsInboxTasks)).toEqual(short);
    expect(periodsWhere(timePlanAllowsKanbanViews)).toEqual(short);
    expect(periodsWhere(timePlanAllowsCalendarView)).toEqual(short);
    expect(periodsWhere(timePlanShowsTimeAndEffort)).toEqual(short);
  });

  it("shows big plans always, and their progress from a month up", () => {
    expect(periodsWhere(timePlanAllowsBigPlans)).toEqual(ALL);
    expect(periodsWhere(timePlanShowsBigPlanProgress)).toEqual(ALL.slice(2));
  });
});

describe("time plans over time", () => {
  it("finds the plans whose span holds the day, both ends in", () => {
    const plans = [
      plan("week", RecurringTaskPeriod.WEEKLY, "2026-06-15", {
        start_date: "2026-06-15" as ADate,
        end_date: "2026-06-21" as ADate,
      }),
      plan("last week", RecurringTaskPeriod.WEEKLY, "2026-06-08", {
        start_date: "2026-06-08" as ADate,
        end_date: "2026-06-14" as ADate,
      }),
      plan("month", RecurringTaskPeriod.MONTHLY, "2026-06-01", {
        start_date: "2026-06-01" as ADate,
        end_date: "2026-06-30" as ADate,
      }),
    ];

    expect(
      findTimePlansThatAreActive(plans, "2026-06-15" as ADate).map(
        (it) => it.name,
      ),
    ).toEqual(["week", "month"]);
    expect(
      findTimePlansThatAreActive(plans, "2026-06-14" as ADate).map(
        (it) => it.name,
      ),
    ).toEqual(["last week", "month"]);
  });

  it("sorts the latest first, the shorter period first on a day, archived last", () => {
    const plans = [
      plan("archived", RecurringTaskPeriod.DAILY, "2026-06-30", {
        archived: true,
      }),
      plan("old", RecurringTaskPeriod.DAILY, "2026-06-01"),
      plan("week", RecurringTaskPeriod.WEEKLY, "2026-06-15"),
      plan("day", RecurringTaskPeriod.DAILY, "2026-06-15"),
    ];

    expect(sortTimePlansNaturally(plans).map((it) => it.name)).toEqual([
      "day",
      "week",
      "old",
      "archived",
    ]);
  });
});
