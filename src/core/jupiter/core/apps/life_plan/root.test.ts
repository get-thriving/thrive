import type { Birthday, LifePlan } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { lifePlanBirthdayDate } from "#/core/apps/life_plan/root";

function lifePlan(birthday: string, birthYear: number): LifePlan {
  return {
    birthday: birthday as Birthday,
    birth_year: birthYear,
  } as LifePlan;
}

describe("lifePlanBirthdayDate", () => {
  it("is the day the user was born", () => {
    expect(lifePlanBirthdayDate(lifePlan("3 Nov", 1990)).toISODate()).toBe(
      "1990-11-03",
    );
  });

  it("refuses a day that year did not have", () => {
    expect(() => lifePlanBirthdayDate(lifePlan("29 Feb", 1991))).toThrow(
      "Invalid birthday date: 29 Feb",
    );
  });
});
