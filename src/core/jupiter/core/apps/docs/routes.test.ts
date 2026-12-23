import { describe, expect, it } from "vitest";

import { docsRoutes } from "#/core/apps/docs/routes";
import { expectSoundRoutes } from "#/core/testing/routes";

describe("docsRoutes", () => {
  it("names modules that are there, with ids that say where", () => {
    const rows = expectSoundRoutes(docsRoutes, `${import.meta.dirname}/routes`);

    expect(rows.length).toBeGreaterThan(0);
  });
});
