import type {
  ADate,
  RecurringTaskDueAtDay,
  RecurringTaskDueAtMonth,
  RecurringTaskGenParams,
  RecurringTaskSkipRule,
} from "@jupiter/webapi-client";
import { Difficulty, Eisen, RecurringTaskPeriod } from "@jupiter/webapi-client";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import {
  dueDateFromGenParams,
  upcomingDueDateFromGenParams,
} from "#/core/common/schedules";

function params(
  period: RecurringTaskPeriod,
  extra: {
    dueAtDay?: number;
    dueAtMonth?: number;
    skipRule?: string;
  } = {},
): RecurringTaskGenParams {
  return {
    period,
    eisen: Eisen.REGULAR,
    difficulty: Difficulty.EASY,
    due_at_day: extra.dueAtDay as RecurringTaskDueAtDay | undefined,
    due_at_month: extra.dueAtMonth as RecurringTaskDueAtMonth | undefined,
    skip_rule: extra.skipRule as RecurringTaskSkipRule | undefined,
  };
}

// A Wednesday in the middle of the second quarter.
const NOW = DateTime.fromISO("2026-05-13T15:30:00");

describe("dueDateFromGenParams", () => {
  it("is due at the end of the period by default", () => {
    expect(dueDateFromGenParams(params(RecurringTaskPeriod.DAILY), NOW)).toBe(
      "2026-05-13",
    );
    expect(dueDateFromGenParams(params(RecurringTaskPeriod.WEEKLY), NOW)).toBe(
      "2026-05-17",
    );
    expect(dueDateFromGenParams(params(RecurringTaskPeriod.MONTHLY), NOW)).toBe(
      "2026-05-31",
    );
    expect(
      dueDateFromGenParams(params(RecurringTaskPeriod.QUARTERLY), NOW),
    ).toBe("2026-06-30");
    expect(dueDateFromGenParams(params(RecurringTaskPeriod.YEARLY), NOW)).toBe(
      "2026-12-31",
    );
  });

  it("is due on the day asked for, counted from the start of the period", () => {
    const day = { dueAtDay: 2 };
    expect(
      dueDateFromGenParams(params(RecurringTaskPeriod.WEEKLY, day), NOW),
    ).toBe("2026-05-12");
    expect(
      dueDateFromGenParams(params(RecurringTaskPeriod.MONTHLY, day), NOW),
    ).toBe("2026-05-02");
    expect(
      dueDateFromGenParams(params(RecurringTaskPeriod.QUARTERLY, day), NOW),
    ).toBe("2026-04-02");
    expect(
      dueDateFromGenParams(params(RecurringTaskPeriod.YEARLY, day), NOW),
    ).toBe("2026-01-02");
  });

  it("is due in the month asked for, at its end or on the day asked for", () => {
    expect(
      dueDateFromGenParams(
        params(RecurringTaskPeriod.QUARTERLY, { dueAtMonth: 2 }),
        NOW,
      ),
    ).toBe("2026-05-31");
    expect(
      dueDateFromGenParams(
        params(RecurringTaskPeriod.QUARTERLY, { dueAtMonth: 2, dueAtDay: 10 }),
        NOW,
      ),
    ).toBe("2026-05-10");
    expect(
      dueDateFromGenParams(
        params(RecurringTaskPeriod.YEARLY, { dueAtMonth: 2 }),
        NOW,
      ),
    ).toBe("2026-02-28");
    expect(
      dueDateFromGenParams(
        params(RecurringTaskPeriod.YEARLY, { dueAtMonth: 11, dueAtDay: 5 }),
        NOW,
      ),
    ).toBe("2026-11-05");
  });
});

describe("upcomingDueDateFromGenParams", () => {
  const today = "2026-05-13" as ADate;

  it("is the due date of this period when it is still to come", () => {
    expect(
      upcomingDueDateFromGenParams(params(RecurringTaskPeriod.WEEKLY), today),
    ).toBe("2026-05-17");
  });

  it("moves to the next period when this one's due date has passed", () => {
    expect(
      upcomingDueDateFromGenParams(
        params(RecurringTaskPeriod.MONTHLY, { dueAtDay: 5 }),
        today,
      ),
    ).toBe("2026-06-05");
  });

  it("skips the periods the skip rule leaves out", () => {
    // Today is day 20586 since 1970, an even one.
    expect(
      upcomingDueDateFromGenParams(
        params(RecurringTaskPeriod.DAILY, { skipRule: "odd" }),
        today,
      ),
    ).toBe("2026-05-14");
    expect(
      upcomingDueDateFromGenParams(
        params(RecurringTaskPeriod.MONTHLY, { skipRule: "even" }),
        today,
      ),
    ).toBe("2026-06-30");
  });

  it("gives up after two years of skipped periods", () => {
    expect(
      upcomingDueDateFromGenParams(
        params(RecurringTaskPeriod.YEARLY, { skipRule: "every 100 99" }),
        today,
      ),
    ).toBe("2050-12-31");
  });
});
