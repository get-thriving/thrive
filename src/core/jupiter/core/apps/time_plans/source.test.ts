import { TimePlanSource } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  allowUserChanges,
  timePlanSourceName,
} from "#/core/apps/time_plans/source";

describe("time plan sources", () => {
  it("names each source", () => {
    expect(timePlanSourceName(TimePlanSource.USER)).toBe("User");
    expect(timePlanSourceName(TimePlanSource.GENERATED)).toBe("Recurring");
  });

  it("lets the user change only the plans they made", () => {
    expect(allowUserChanges(TimePlanSource.USER)).toBe(true);
    expect(allowUserChanges(TimePlanSource.GENERATED)).toBe(false);
  });
});
