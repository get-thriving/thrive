import { TimePlanActivityFeasability } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  compareTimePlanActivityFeasability,
  timePlanActivityFeasabilityName,
} from "#/core/apps/time_plans/sub/activity/feasability";

const ALL = [
  TimePlanActivityFeasability.MUST_DO,
  TimePlanActivityFeasability.NICE_TO_HAVE,
  TimePlanActivityFeasability.STRETCH,
];

describe("time plan activity feasability", () => {
  it("names each one", () => {
    expect(ALL.map(timePlanActivityFeasabilityName)).toEqual([
      "Must Do",
      "Nice To Have",
      "Stretch",
    ]);
  });

  it("orders must do first and stretch last", () => {
    expect([...ALL].reverse().sort(compareTimePlanActivityFeasability)).toEqual(
      ALL,
    );
  });
});
