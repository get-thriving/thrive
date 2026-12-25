import { describe, expect, it } from "vitest";

import { todosRoutes } from "#/core/apps/todo/routes";
import { expectSoundRoutes } from "#/core/testing/routes";

describe("todosRoutes", () => {
  it("names modules that are there, with ids that say where", () => {
    const rows = expectSoundRoutes(
      todosRoutes,
      `${import.meta.dirname}/routes`,
    );

    expect(rows.length).toBeGreaterThan(0);
  });
});
