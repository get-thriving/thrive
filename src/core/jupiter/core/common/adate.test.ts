import type { ADate } from "@jupiter/webapi-client";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import {
  aDateToDate,
  allDaysBetween,
  compareADate,
  dateToAdate,
  strToADate,
} from "#/core/common/adate";

describe("adate", () => {
  it("reads a date from its ISO form and writes it back", () => {
    const date = aDateToDate("2026-06-15" as ADate);

    expect(date.year).toBe(2026);
    expect(date.month).toBe(6);
    expect(date.day).toBe(15);
    expect(dateToAdate(date)).toBe("2026-06-15");
    expect(strToADate("2026-06-15")).toBe("2026-06-15");
  });

  it("refuses something that is not a date", () => {
    expect(() => aDateToDate("not a date" as ADate)).toThrow(
      "Invalid date: not a date",
    );
  });

  it("orders dates, with no date last", () => {
    const early = "2026-01-01" as ADate;
    const late = "2026-12-31" as ADate;

    expect(compareADate(early, late)).toBe(-1);
    expect(compareADate(late, early)).toBe(1);
    expect(compareADate(early, early)).toBe(0);
    expect(compareADate(undefined, early)).toBe(1);
    expect(compareADate(early, null)).toBe(-1);
    expect(compareADate(null, undefined)).toBe(0);
  });

  it("lists every day from the first to the last, both in", () => {
    expect(
      allDaysBetween("2026-02-27" as ADate, "2026-03-02" as ADate),
    ).toEqual(["2026-02-27", "2026-02-28", "2026-03-01", "2026-03-02"]);
    expect(
      allDaysBetween("2026-03-02" as ADate, "2026-03-01" as ADate),
    ).toEqual([]);
  });

  it("keeps a date as a date wherever it is read", () => {
    const date = DateTime.fromObject({ year: 2026, month: 1, day: 9 });
    expect(dateToAdate(date as DateTime<true>)).toBe("2026-01-09");
  });
});
