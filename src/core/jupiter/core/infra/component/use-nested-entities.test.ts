import { describe, expect, it } from "vitest";

import { DisplayType } from "#/core/infra/component/use-nested-entities";

describe("DisplayType", () => {
  it("goes from the root down to the leaflet, then the tools", () => {
    expect([
      DisplayType.ROOT,
      DisplayType.TRUNK,
      DisplayType.BRANCH,
      DisplayType.LEAF,
      DisplayType.LEAFLET,
      DisplayType.TOOL,
    ]).toEqual([0, 1, 2, 3, 4, 5]);
  });
});
