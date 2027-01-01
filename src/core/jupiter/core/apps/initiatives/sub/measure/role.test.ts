import { InitiativeMeasureRole } from "@jupiter/webapi-client";
import { expect, it } from "vitest";

import { initiativeMeasureRoleName } from "#/core/apps/initiatives/sub/measure/role";

it("names every role", () => {
  expect(initiativeMeasureRoleName(InitiativeMeasureRole.OUTCOME)).toBe(
    "Outcome",
  );
  expect(initiativeMeasureRoleName(InitiativeMeasureRole.EFFORT)).toBe(
    "Effort",
  );
});
