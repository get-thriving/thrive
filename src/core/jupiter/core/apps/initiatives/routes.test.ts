import { expect, it } from "vitest";

import { initiativesRoutes } from "#/core/apps/initiatives/routes";
import { expectSoundRoutes } from "#/core/testing/routes";

it("names modules that are there, with ids that say where", () => {
  const rows = expectSoundRoutes(
    initiativesRoutes,
    `${import.meta.dirname}/routes`,
  );

  expect(rows.length).toBe(6);
});
