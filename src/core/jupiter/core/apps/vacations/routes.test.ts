import { describe, expect, it } from "vitest";

import { vacationsRoutes } from "#/core/apps/vacations/routes";
import { expectSoundRoutes } from "#/core/testing/routes";

describe("vacationsRoutes", () => {
  it("names modules that are there, with ids that say where", () => {
    const rows = expectSoundRoutes(
      vacationsRoutes,
      `${import.meta.dirname}/routes`,
    );

    expect(rows.length).toBeGreaterThan(0);
  });
});
