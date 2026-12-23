import { describe, expect, it } from "vitest";

import { metricsRoutes } from "#/core/apps/metrics/routes";
import { expectSoundRoutes } from "#/core/testing/routes";

describe("metricsRoutes", () => {
  it("names modules that are there, with ids that say where", () => {
    const rows = expectSoundRoutes(
      metricsRoutes,
      `${import.meta.dirname}/routes`,
    );

    expect(rows.length).toBeGreaterThan(0);
  });
});
