import type { ADate, Milestone } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { sortMilestonesNaturally } from "#/core/apps/life_plan/sub/milestones/root";

describe("sortMilestonesNaturally", () => {
  it("sorts by date", () => {
    const milestones = ["2030-01-01", "2027-06-01", "2028-03-15"].map(
      (date) => ({ date: date as ADate }) as Milestone,
    );

    expect(
      sortMilestonesNaturally(milestones).map((milestone) => milestone.date),
    ).toEqual(["2027-06-01", "2028-03-15", "2030-01-01"]);
  });
});
