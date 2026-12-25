import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  allHigherPeriods,
  comparePeriods,
  oneLessThanPeriod,
  oneMoreThanPeriod,
  periodName,
} from "#/core/common/recurring-task-period";

const ALL = [
  RecurringTaskPeriod.DAILY,
  RecurringTaskPeriod.WEEKLY,
  RecurringTaskPeriod.MONTHLY,
  RecurringTaskPeriod.QUARTERLY,
  RecurringTaskPeriod.YEARLY,
];

describe("recurring task periods", () => {
  it("names each period, shorter on a small screen", () => {
    expect(ALL.map((period) => periodName(period))).toEqual([
      "Daily",
      "Weekly",
      "Monthly",
      "Quarterly",
      "Yearly",
    ]);
    expect(ALL.map((period) => periodName(period, false))).toEqual([
      "Day",
      "Wk",
      "Mnth",
      "Qrt",
      "Yr",
    ]);
  });

  it("steps one period down and up", () => {
    expect(ALL.slice(1).map(oneLessThanPeriod)).toEqual(ALL.slice(0, -1));
    expect(ALL.slice(0, -1).map(oneMoreThanPeriod)).toEqual(ALL.slice(1));
    expect(() => oneLessThanPeriod(RecurringTaskPeriod.DAILY)).toThrow(
      "one less",
    );
    expect(() => oneMoreThanPeriod(RecurringTaskPeriod.YEARLY)).toThrow(
      "one more",
    );
  });

  it("orders periods from the day to the year", () => {
    expect([...ALL].reverse().sort(comparePeriods)).toEqual(ALL);
    expect(
      comparePeriods(RecurringTaskPeriod.MONTHLY, RecurringTaskPeriod.MONTHLY),
    ).toBe(0);
  });

  it("lists a period and those above it", () => {
    expect(new Set(allHigherPeriods(RecurringTaskPeriod.MONTHLY))).toEqual(
      new Set([
        RecurringTaskPeriod.MONTHLY,
        RecurringTaskPeriod.QUARTERLY,
        RecurringTaskPeriod.YEARLY,
      ]),
    );
    expect(new Set(allHigherPeriods(RecurringTaskPeriod.DAILY))).toEqual(
      new Set(ALL),
    );
  });
});
