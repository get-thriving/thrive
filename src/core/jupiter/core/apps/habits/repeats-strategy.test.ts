import { HabitRepeatsStrategy } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { strategyName } from "#/core/apps/habits/repeats-strategy";

describe("strategyName", () => {
  it("names each way of spreading the repeats of a habit", () => {
    expect(strategyName(HabitRepeatsStrategy.ALL_SAME)).toBe("Same Time");
    expect(strategyName(HabitRepeatsStrategy.SPREAD_OUT_NO_OVERLAP)).toBe(
      "Spread Out",
    );
  });
});
