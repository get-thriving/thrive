import { expect, it } from "vitest";

import { initiativeRange } from "#/core/apps/initiatives/initiative-range";

it("goes from the first day of the start to the last of the end", () => {
  expect(
    initiativeRange({ start_date: "2026-Q2", end_date: "2027-02" }),
  ).toEqual({ start: "2026-04-01", end: "2027-02-28" });
});
