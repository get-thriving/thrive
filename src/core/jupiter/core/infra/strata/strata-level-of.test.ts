import { describe, expect, it } from "vitest";

import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { strataLevelOf } from "#/core/infra/strata/strata-level-of";

describe("strataLevelOf", () => {
  it("is the level of a panel", () => {
    for (const level of [
      DisplayType.TRUNK,
      DisplayType.BRANCH,
      DisplayType.LEAF,
      DisplayType.LEAFLET,
      DisplayType.TOOL,
    ]) {
      expect(strataLevelOf({ displayType: level })).toBe(level);
    }
  });

  it("is null for what is no panel", () => {
    expect(strataLevelOf({ displayType: DisplayType.ROOT })).toBeNull();
    expect(strataLevelOf({})).toBeNull();
    expect(strataLevelOf(null)).toBeNull();
    expect(strataLevelOf("trunk")).toBeNull();
  });
});
