import { describe, expect, it } from "vitest";

import { journalsRoutes } from "#/core/apps/journals/routes";
import { expectSoundRoutes } from "#/core/testing/routes";

describe("journalsRoutes", () => {
  it("names modules that are there, with ids that say where", () => {
    const rows = expectSoundRoutes(
      journalsRoutes,
      `${import.meta.dirname}/routes`,
    );

    expect(rows.length).toBeGreaterThan(0);
  });
});
