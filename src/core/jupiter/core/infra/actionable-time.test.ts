import type { Timezone } from "@jupiter/webapi-client";
import { Settings } from "luxon";
import { afterEach, beforeEach, describe, expect, it } from "vitest";

import {
  ActionableTime,
  actionableTimeToDateTime,
} from "#/core/infra/actionable-time";

const ZONE = "Europe/Bucharest" as Timezone;

describe("actionableTimeToDateTime", () => {
  beforeEach(() => {
    Settings.now = () => Date.parse("2026-06-15T09:00:00Z");
  });

  afterEach(() => {
    Settings.now = () => Date.now();
  });

  it("is now, in a week or in a month, in the user's time zone", () => {
    const at = (time: ActionableTime) =>
      actionableTimeToDateTime(time, ZONE).toISO();

    expect(at(ActionableTime.NOW)).toBe("2026-06-15T12:00:00.000+03:00");
    expect(at(ActionableTime.ONE_WEEK)).toBe("2026-06-22T12:00:00.000+03:00");
    expect(at(ActionableTime.ONE_MONTH)).toBe("2026-07-15T12:00:00.000+03:00");
  });
});
