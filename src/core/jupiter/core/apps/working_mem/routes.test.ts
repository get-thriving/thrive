import { describe, expect, it } from "vitest";

import { workingMemRoutes } from "#/core/apps/working_mem/routes";
import { expectSoundRoutes } from "#/core/testing/routes";

describe("workingMemRoutes", () => {
  it("names modules that are there, with ids that say where", () => {
    const rows = expectSoundRoutes(
      workingMemRoutes,
      `${import.meta.dirname}/routes`,
    );

    expect(rows.length).toBeGreaterThan(0);
  });
});
