import { TimePlanActivityDoneness } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { timePlanActivityDonenessName } from "#/core/apps/time_plans/sub/activity/doneness";

describe("timePlanActivityDonenessName", () => {
  it("names each doneness", () => {
    expect(timePlanActivityDonenessName(TimePlanActivityDoneness.DONE)).toBe(
      "Finished",
    );
    expect(timePlanActivityDonenessName(TimePlanActivityDoneness.WORKING)).toBe(
      "Working",
    );
    expect(
      timePlanActivityDonenessName(TimePlanActivityDoneness.NOT_DONE),
    ).toBe("Not Started");
  });
});
