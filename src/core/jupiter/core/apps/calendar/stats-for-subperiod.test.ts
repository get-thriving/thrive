import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { statsForSubperiod } from "#/core/apps/calendar/stats-for-subperiod";
import { someCalendarStats } from "#/core/apps/calendar/testing/calendar";

const JUNE = someCalendarStats(RecurringTaskPeriod.MONTHLY, "2026-06-01", {
  habit_cnt: 3,
});

describe("statsForSubperiod", () => {
  it("gives the stats of the sub-period that starts on the day", () => {
    expect(
      statsForSubperiod(
        { subperiod: RecurringTaskPeriod.MONTHLY, per_subperiod: [JUNE] },
        RecurringTaskPeriod.MONTHLY,
        "2026-06-01",
      ),
    ).toBe(JUNE);
  });

  it("gives no events for a sub-period the stats leave out", () => {
    expect(
      statsForSubperiod(
        { subperiod: RecurringTaskPeriod.MONTHLY, per_subperiod: [JUNE] },
        RecurringTaskPeriod.MONTHLY,
        "2026-07-01",
      ),
    ).toEqual(someCalendarStats(RecurringTaskPeriod.MONTHLY, "2026-07-01"));
  });
});
