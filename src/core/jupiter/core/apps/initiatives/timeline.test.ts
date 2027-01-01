import { describe, expect, it } from "vitest";

import {
  initiativeTimeline,
  initiativeTimelineBar,
  initiativeTimelinePosition,
} from "#/core/apps/initiatives/timeline";
import { TODAY } from "#/core/apps/initiatives/testing/initiative";

const between = (start: string, end: string) => ({
  start_date: start,
  end_date: end,
});
const names = (timeline: ReturnType<typeof initiativeTimeline>) =>
  timeline.quarters.map((quarter) => quarter.name);

describe("initiativeTimeline", () => {
  it("has four quarters at the least, from that of today", () => {
    const timeline = initiativeTimeline([], TODAY, 8);
    expect(timeline).toMatchObject({ from: "2026-04-01", to: "2027-03-31" });
    expect(names(timeline)).toEqual(["2026 Q2", "Q3", "Q4", "2027"]);
    expect(timeline.quarters[0].at).toBe(0);
  });

  it("fits every initiative, in whole quarters", () => {
    const timeline = initiativeTimeline(
      [between("2026-Q1", "2026-07"), between("2026-02", "2027-05")],
      TODAY,
      8,
    );
    expect(timeline).toMatchObject({ from: "2026-01-01", to: "2027-06-30" });
  });

  it("names the years when there are too many quarters to", () => {
    const timeline = initiativeTimeline(
      [between("2025-Q4", "2028-Q4")],
      TODAY,
      8,
    );
    expect(names(timeline)).toEqual(["2026", "2027", "2028"]);
    expect(timeline.quarters[0].at).toBeCloseTo(1 / 13, 1);
  });

  it("names only some of the years when there are too many of those", () => {
    expect(
      names(initiativeTimeline([between("2026-Q1", "2045-Q4")], TODAY, 8)),
    ).toEqual(["2026", "2029", "2032", "2035", "2038", "2041", "2044"]);
  });
});

describe("where something is on a timeline", () => {
  const year = { from: "2026-01-01", to: "2026-12-31" };

  it("is a part of the whole, and never outside of it", () => {
    expect(initiativeTimelinePosition(year, "2026-01-01")).toBe(0);
    expect(initiativeTimelinePosition(year, TODAY)).toBeCloseTo(0.452, 3);
    expect(initiativeTimelinePosition(year, "2025-01-01")).toBe(0);
    expect(initiativeTimelinePosition(year, "2028-01-01")).toBe(1);
  });

  it("is a bar for an initiative, its last day included", () => {
    expect(initiativeTimelineBar(year, between("2026-01", "2026-12"))).toEqual({
      left: 0,
      width: 1,
    });
    const bar = initiativeTimelineBar(year, between("2026-Q3", "2026-Q4"));
    expect(bar.left).toBeCloseTo(181 / 365, 5);
    expect(bar.left + bar.width).toBe(1);
  });
});
