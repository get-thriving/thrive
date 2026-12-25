import { describe, expect, it } from "vitest";

import { timePlansRoutes } from "#/core/apps/time_plans/routes";
import { expectSoundRoutes } from "#/core/testing/routes";

describe("timePlansRoutes", () => {
  it("names modules that are there, with ids that say where", () => {
    const rows = expectSoundRoutes(
      timePlansRoutes,
      `${import.meta.dirname}/routes`,
    );

    expect(rows.length).toBeGreaterThan(0);
  });
});
