import { describe, expect, it } from "vitest";

import { smartListsRoutes } from "#/core/apps/smart_lists/routes";
import { expectSoundRoutes } from "#/core/testing/routes";

describe("smartListsRoutes", () => {
  it("names modules that are there, with ids that say where", () => {
    const rows = expectSoundRoutes(
      smartListsRoutes,
      `${import.meta.dirname}/routes`,
    );

    expect(rows.length).toBeGreaterThan(0);
  });
});
