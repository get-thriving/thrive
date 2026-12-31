import { describe, expect, it } from "vitest";

import { lifePlanRoutes } from "#/core/apps/life_plan/routes";
import { expectSoundRoutes } from "#/core/testing/routes";

describe("lifePlanRoutes", () => {
  it("names modules that are there, with ids that say where", () => {
    const rows = expectSoundRoutes(
      lifePlanRoutes,
      `${import.meta.dirname}/routes`,
    );

    expect(rows.length).toBeGreaterThan(0);
  });
});
