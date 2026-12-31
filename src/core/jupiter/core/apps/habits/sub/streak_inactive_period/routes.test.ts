import { describe, expect, it } from "vitest";

import { habitLocation } from "#/core/apps/habits/sub/streak_inactive_period/routes";

describe("habitLocation", () => {
  it("points at the page of a habit, keeping a query", () => {
    expect(habitLocation("7")).toBe("/app/workspace/apps/habits/habits/7");
    expect(habitLocation("7", "?tab=streak")).toBe(
      "/app/workspace/apps/habits/habits/7?tab=streak",
    );
    expect(habitLocation("7", "tab=streak")).toBe(
      "/app/workspace/apps/habits/habits/7?tab=streak",
    );
  });
});
