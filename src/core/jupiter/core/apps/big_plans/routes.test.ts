import { describe, expect, it } from "vitest";

import { bigPlansRoutes } from "#/core/apps/big_plans/routes";
import { expectSoundRoutes } from "#/core/testing/routes";

describe("bigPlansRoutes", () => {
  it("names modules that are there, with ids that say where", () => {
    const rows = expectSoundRoutes(
      bigPlansRoutes,
      `${import.meta.dirname}/routes`,
    );

    expect(rows.length).toBeGreaterThan(0);
  });
});
