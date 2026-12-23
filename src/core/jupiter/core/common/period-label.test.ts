import type { ADate } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { periodLabel } from "#/core/common/period-label";

const WEDNESDAY = "2026-11-18" as ADate;

describe("periodLabel", () => {
  it("names each period by where it starts", () => {
    expect(periodLabel(RecurringTaskPeriod.YEARLY, "2026-01-01" as ADate)).toBe(
      "2026",
    );
    expect(
      periodLabel(RecurringTaskPeriod.QUARTERLY, "2026-10-01" as ADate),
    ).toBe("Q4 · Oct");
    expect(
      periodLabel(RecurringTaskPeriod.MONTHLY, "2026-11-01" as ADate),
    ).toBe("November");
    expect(periodLabel(RecurringTaskPeriod.WEEKLY, "2026-11-16" as ADate)).toBe(
      "W47 · Nov 16",
    );
    expect(periodLabel(RecurringTaskPeriod.DAILY, WEDNESDAY)).toBe(
      "Wed · Nov 18",
    );
  });

  it("says the year when asked to", () => {
    expect(periodLabel(RecurringTaskPeriod.YEARLY, WEDNESDAY, true)).toBe(
      "2026",
    );
    expect(periodLabel(RecurringTaskPeriod.QUARTERLY, WEDNESDAY, true)).toBe(
      "Q4 · Nov 2026",
    );
    expect(periodLabel(RecurringTaskPeriod.MONTHLY, WEDNESDAY, true)).toBe(
      "November 2026",
    );
    expect(periodLabel(RecurringTaskPeriod.WEEKLY, WEDNESDAY, true)).toBe(
      "W47 · Nov 18, 2026",
    );
    expect(periodLabel(RecurringTaskPeriod.DAILY, WEDNESDAY, true)).toBe(
      "Wed · Nov 18, 2026",
    );
  });
});
