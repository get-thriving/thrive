import { describe, expect, it } from "vitest";

import { habitsRoutes } from "#/core/apps/habits/routes";
import { expectSoundRoutes } from "#/core/testing/routes";

describe("habitsRoutes", () => {
  it("names modules that are there, with ids that say where", () => {
    const rows = expectSoundRoutes(
      habitsRoutes,
      `${import.meta.dirname}/routes`,
    );

    expect(rows.length).toBeGreaterThan(0);
  });
});
