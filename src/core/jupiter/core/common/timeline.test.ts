import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { inferTimeline } from "#/core/common/timeline";

function at(iso: string): DateTime {
  return DateTime.fromISO(iso);
}

describe("inferTimeline", () => {
  it("places a period in its year, quarter, month, week and day", () => {
    // A Wednesday in week 25.
    const now = at("2026-06-17T10:00:00");

    expect(inferTimeline(RecurringTaskPeriod.DAILY, now)).toBe(
      "2026,Q2,Jun,W25,D3",
    );
    expect(inferTimeline(RecurringTaskPeriod.WEEKLY, now)).toBe(
      "2026,Q2,Jun,W25",
    );
    expect(inferTimeline(RecurringTaskPeriod.MONTHLY, now)).toBe("2026,Q2,Jun");
    expect(inferTimeline(RecurringTaskPeriod.QUARTERLY, now)).toBe("2026,Q2");
    expect(inferTimeline(RecurringTaskPeriod.YEARLY, now)).toBe("2026");
  });

  it("places a week by the day it starts on", () => {
    // Sunday the 1st of March; its week starts on the 23rd of February.
    expect(inferTimeline(RecurringTaskPeriod.WEEKLY, at("2026-03-01"))).toBe(
      "2026,Q1,Feb,W9",
    );
  });

  it("calls a week that starts in December and runs into a new year W53", () => {
    // Monday the 29th of December 2025 starts week 1 of 2026.
    expect(inferTimeline(RecurringTaskPeriod.WEEKLY, at("2026-01-02"))).toBe(
      "2025,Q4,Dec,W53",
    );
  });
});
