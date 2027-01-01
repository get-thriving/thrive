import { expect, it } from "vitest";

import { suggestedTargetDates } from "#/core/apps/initiatives/sub/measure/suggested-dates";
import { TODAY } from "#/core/apps/initiatives/testing/initiative";

const suggest = (start: string, end: string) =>
  suggestedTargetDates({ start, end }, TODAY).map(
    ({ label, date }) => `${label}: ${date}`,
  );

it("has the ends of the months and quarters from today", () => {
  expect(suggest("2026-01-01", "2027-12-31")).toEqual([
    "End of June 2026: 2026-06-30",
    "End of July 2026: 2026-07-31",
    "End of August 2026: 2026-08-31",
    "End of Q2 2026: 2026-06-30",
    "End of Q3 2026: 2026-09-30",
    "End of Q4 2026: 2026-12-31",
    "End of Q1 2027: 2027-03-31",
    "End of the initiative: 2027-12-31",
  ]);
});

it("goes from the start of an initiative that is to come, and not past its end", () => {
  expect(suggest("2026-10-01", "2026-12-31")).toEqual([
    "End of October 2026: 2026-10-31",
    "End of November 2026: 2026-11-30",
    "End of the initiative: 2026-12-31",
  ]);
});
