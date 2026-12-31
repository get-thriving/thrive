import { describe, expect, it } from "vitest";

import { strataTrunkLabel } from "#/core/infra/strata/strata-trunk-label";

function labelFor(pathname: string) {
  return typeof strataTrunkLabel === "function"
    ? strataTrunkLabel({ loaderData: undefined, pathname, params: {} })
    : strataTrunkLabel;
}

describe("strataTrunkLabel", () => {
  it("is the name of the app's place on the rail", () => {
    expect(labelFor("/app/workspace/apps/habits")).toBe("Habits");
    expect(labelFor("/app/workspace/apps/habits/stacks")).toBe("Habits");
  });
});
