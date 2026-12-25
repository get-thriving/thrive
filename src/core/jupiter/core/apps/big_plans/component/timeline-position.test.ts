import type { ADate } from "@jupiter/webapi-client";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import {
  computeBigPlanTimelinePosition,
  computeMarkerPosition,
} from "#/core/apps/big_plans/component/timeline-position";
import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";

// 2026 has 365 days.
const YEAR = DateTime.fromISO("2026-06-15T09:00:00Z", { zone: "UTC" });

function barOf(actionable: string | null, due: string | null) {
  return computeBigPlanTimelinePosition(
    YEAR,
    aBigPlan("1", "Plan", {
      actionable_date: actionable as ADate | null,
      due_date: due as ADate | null,
    }),
  );
}

describe("where a date falls in the year", () => {
  it.each([
    ["2026-01-01", 1 / 365],
    ["2026-07-02", 183 / 365],
    ["2026-12-31", 1],
    ["2025-12-31", 0],
    ["2027-01-01", 1],
  ])("%s is at %f", (date, at) => {
    expect(computeMarkerPosition(YEAR, date as ADate)).toBeCloseTo(at, 6);
  });
});

describe("the bar of a big plan", () => {
  it("runs from when it is actionable to when it is due", () => {
    const bar = barOf("2026-02-01", "2026-07-01");

    expect(bar.leftMargin).toBeCloseTo(32 / 365, 6);
    expect(bar.width).toBeCloseTo((182 - 32) / 365, 6);
  });

  it("is cut to the year, at both ends", () => {
    const bar = barOf("2025-11-01", "2027-02-01");

    expect(bar.leftMargin).toBe(0);
    expect(bar.width).toBe(1);
  });

  it("leads up to the due date when that is the only date", () => {
    // It used to start mid-year, and so had a negative width.
    const bar = barOf(null, "2026-03-01");

    expect(bar.leftMargin).toBeCloseTo(60 / 365 - 0.1, 6);
    expect(bar.width).toBeCloseTo(0.1, 6);
  });

  it("starts at the year's start when the only date is due early in it", () => {
    const bar = barOf(null, "2026-01-10");

    expect(bar.leftMargin).toBe(0);
    expect(bar.width).toBeCloseTo(10 / 365, 6);
  });

  it("is nothing, not negative, when it is due before it is actionable", () => {
    expect(barOf("2026-09-01", "2026-03-01").width).toBe(0);
  });

  it("is nothing when it was due before the year", () => {
    expect(barOf("2025-03-01", "2025-06-01").width).toBe(0);
  });

  it("runs on a little from when it is actionable, but not past the year", () => {
    expect(barOf("2026-03-01", null).width).toBeCloseTo(0.1, 6);
    expect(barOf("2026-12-20", null).width).toBeCloseTo(1 - 354 / 365, 6);
  });

  it("sits mid-year when it has no dates", () => {
    const bar = barOf(null, null);

    expect(bar.leftMargin).toBe(0.45);
    expect(bar.width).toBeCloseTo(0.1, 6);
  });

  it("is big enough on a small screen, and still in the year", () => {
    const short = barOf("2026-02-01", "2026-02-10");
    expect(short.betterLeftMargin).toBe(short.leftMargin);
    expect(short.betterWidth).toBe(0.4);

    const late = barOf("2026-11-01", "2026-12-31");
    expect(late.betterLeftMargin).toBe(0.6);
    expect(late.betterWidth).toBeCloseTo(0.4, 6);

    const long = barOf("2026-08-01", "2027-03-01");
    expect(long.betterLeftMargin + long.betterWidth).toBeLessThanOrEqual(1);
  });
});
