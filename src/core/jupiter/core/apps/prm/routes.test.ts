import { describe, expect, it } from "vitest";

import { prmRoutes } from "#/core/apps/prm/routes";
import { expectSoundRoutes } from "#/core/testing/routes";

describe("prmRoutes", () => {
  it("names modules that are there, with ids that say where", () => {
    const rows = expectSoundRoutes(prmRoutes, `${import.meta.dirname}/routes`);

    expect(rows.length).toBeGreaterThan(0);
  });
});
