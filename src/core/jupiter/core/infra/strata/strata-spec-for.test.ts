import { describe, expect, it } from "vitest";

import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { strataSpecFor } from "#/core/infra/strata/strata-spec-for";

describe("strataSpecFor", () => {
  it("makes a panel of the size the route declares", () => {
    expect(
      strataSpecFor("m1", {
        displayType: DisplayType.LEAF,
        strata: { size: "S", grow: true },
      }),
    ).toEqual({ key: "m1", kind: "route", size: 1, grow: true });
    expect(
      strataSpecFor("m2", {
        displayType: DisplayType.BRANCH,
        strata: { size: "FULL" },
      }),
    ).toEqual({ key: "m2", kind: "route", size: "full", grow: false });
  });

  it("falls back to the level's size when the route declares none", () => {
    expect(strataSpecFor("t", { displayType: DisplayType.TRUNK })?.size).toBe(
      3,
    );
    expect(strataSpecFor("l", { displayType: DisplayType.LEAFLET })?.size).toBe(
      2,
    );
    expect(
      strataSpecFor("x", {
        displayType: DisplayType.LEAF,
        strata: { size: "XL" },
      })?.size,
    ).toBe(2);
    expect(
      strataSpecFor("y", {
        displayType: DisplayType.TOOL,
        strata: { size: "M", grow: "yes" },
      })?.size,
    ).toBe(3);
  });

  it("is no panel for a route that is not one", () => {
    expect(strataSpecFor("r", { displayType: DisplayType.ROOT })).toBeNull();
  });
});
