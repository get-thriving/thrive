import { describe, expect, it } from "vitest";

import { choresRoutes } from "#/core/apps/chores/routes";
import { expectSoundRoutes } from "#/core/testing/routes";

describe("choresRoutes", () => {
  it("names modules that are there, with ids that say where", () => {
    const rows = expectSoundRoutes(
      choresRoutes,
      `${import.meta.dirname}/routes`,
    );

    expect(rows.length).toBeGreaterThan(0);
  });
});
