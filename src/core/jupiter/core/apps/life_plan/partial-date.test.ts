import type {
  ADate,
  MilestoneSummary,
  PartialDate,
} from "@jupiter/webapi-client";
import { PartialDateType } from "@jupiter/webapi-client";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import {
  isMilestonePartialDate,
  midDate,
  partialDateEncode,
  partialDateExtract,
} from "#/core/apps/life_plan/partial-date";

function pd(text: string): PartialDate {
  return text as PartialDate;
}

const BIRTHDAY = DateTime.fromISO("1990-11-03") as DateTime<true>;
const TODAY = DateTime.fromISO("2026-06-15") as DateTime<true>;
const MILESTONES = [
  { ref_id: "7", date: "2030-09-01" as ADate } as MilestoneSummary,
];

const ALL = [
  "absolute-year-month-day 2026 6 15",
  "absolute-year-month 2026 6",
  "absolute-year 2026",
  "relative-year 40",
  "relative-decade 30",
  "milestone 7",
  "present",
  "start",
  "end",
];

describe("partial dates", () => {
  it("reads every kind and writes it back the same", () => {
    for (const text of ALL) {
      expect(partialDateEncode(partialDateExtract(pd(text)))).toBe(text);
    }
  });

  it("reads the parts of each kind", () => {
    expect(partialDateExtract(pd("absolute-year-month-day 2026 6 15"))).toEqual(
      {
        type: PartialDateType.ABSOLUTE_YEAR_MONTH_DAY,
        grossType: "absolute",
        year: 2026,
        month: 6,
        day: 15,
        milestoneRefId: undefined,
      },
    );
    expect(partialDateExtract(pd("relative-decade 30"))).toMatchObject({
      grossType: "relative",
      relativeType: "decade",
      year: 30,
      month: "N/A",
    });
    expect(partialDateExtract(pd("milestone 7"))).toMatchObject({
      grossType: "milestone",
      milestoneRefId: "7",
      year: "N/A",
    });
    expect(partialDateExtract(pd("present")).grossType).toBe("present");
  });

  it("refuses a kind it does not know, or one that is missing a number", () => {
    expect(() => partialDateExtract(pd("someday"))).toThrow(
      "Invalid partial date type: someday",
    );
    for (const text of [
      "absolute-year-month-day 2026 6",
      "absolute-year-month 2026",
      "absolute-year",
      "relative-year soon",
      "relative-decade",
      "milestone",
    ]) {
      expect(() => partialDateExtract(pd(text)), text).toThrow(
        `Invalid partial date: ${text}`,
      );
    }
  });

  it("knows a milestone by its kind", () => {
    expect(isMilestonePartialDate(pd("milestone 7"))).toBe(true);
    expect(isMilestonePartialDate(pd("present"))).toBe(false);
  });

  it("puts each kind at the middle of what it spans", () => {
    const mid = (text: string) =>
      midDate(pd(text), BIRTHDAY, TODAY, MILESTONES).toISODate();

    expect(mid("absolute-year-month-day 2026 6 15")).toBe("2026-06-15");
    expect(mid("absolute-year-month 2026 6")).toBe("2026-06-15");
    expect(mid("absolute-year 2026")).toBe("2026-07-01");
    expect(mid("relative-year 40")).toBe("2030-07-01");
    expect(mid("relative-decade 30")).toBe("2025-07-01");
    expect(mid("milestone 7")).toBe("2030-09-01");
    expect(mid("present")).toBe("2026-06-15");
    expect(mid("start")).toBe("1990-11-03");
    expect(mid("end")).toBe("2090-11-03");
  });

  it("refuses a milestone it does not have, and a day that is not one", () => {
    expect(() =>
      midDate(pd("milestone 8"), BIRTHDAY, TODAY, MILESTONES),
    ).toThrow("Milestone not found: 8");
    expect(() =>
      midDate(pd("absolute-year-month-day 2026 2 30"), BIRTHDAY, TODAY, []),
    ).toThrow("Invalid partial date: absolute-year-month-day 2026 2 30");
  });
});
