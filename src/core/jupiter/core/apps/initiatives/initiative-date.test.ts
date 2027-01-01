import { describe, expect, it } from "vitest";

import {
  dayName,
  dayNameFrom,
  dayNameInYear,
  initiativeDateFirstDay,
  initiativeDateLastDay,
  initiativeDateName,
  initiativeDateYear,
  initiativeDatesName,
  initiativeMonth,
  initiativeMonthOf,
  initiativeQuarter,
} from "#/core/apps/initiatives/initiative-date";

describe("the month or quarter of an initiative", () => {
  it("is written as the WebAPI writes it", () => {
    expect(initiativeMonth(2027, 7)).toBe("2027-07");
    expect(initiativeMonth(2027, 12)).toBe("2027-12");
    expect(initiativeQuarter(2027, 3)).toBe("2027-Q3");
    expect(initiativeMonthOf("2027-07-15")).toBe("2027-07");
  });

  it.each([
    ["2027-07", 2027, "2027-07-01", "2027-07-31", "Jul 2027"],
    ["2028-02", 2028, "2028-02-01", "2028-02-29", "Feb 2028"],
    ["2027-Q1", 2027, "2027-01-01", "2027-03-31", "Q1 2027"],
    ["2027-Q4", 2027, "2027-10-01", "2027-12-31", "Q4 2027"],
  ])("reads %s", (date, year, first, last, name) => {
    expect(initiativeDateYear(date)).toBe(year);
    expect(initiativeDateFirstDay(date)).toBe(first);
    expect(initiativeDateLastDay(date)).toBe(last);
    expect(initiativeDateName(date)).toBe(name);
  });

  it.each([
    ["2027-01", "2027-12", "Jan to Dec 2027"],
    ["2026-Q4", "2027-Q1", "Q4 2026 to Q1 2027"],
    ["2027-Q2", "2027-Q2", "Q2 2027"],
    ["2027-03", "2027-Q4", "Mar to Q4 2027"],
  ])("names the time from %s to %s", (start, end, name) => {
    expect(initiativeDatesName(start, end)).toBe(name);
  });
});

describe("the name of a day", () => {
  it("has its year only where that is not clear", () => {
    expect(dayName("2027-03-01")).toBe("1 Mar 2027");
    expect(dayNameInYear("2027-03-01")).toBe("1 Mar");
    expect(dayNameFrom("2027-03-01", "2027-06-15")).toBe("1 Mar");
    expect(dayNameFrom("2028-03-01", "2027-06-15")).toBe("1 Mar 2028");
  });
});
