import { Eisen } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { compareEisen, eisenIcon, eisenName } from "#/core/common/eisen";

describe("eisen", () => {
  it("gives each kind a name and an icon", () => {
    expect(eisenName(Eisen.REGULAR)).toBe("Regular");
    expect(eisenName(Eisen.IMPORTANT)).toBe("Important");
    expect(eisenName(Eisen.URGENT)).toBe("Urgent");
    expect(eisenName(Eisen.IMPORTANT_AND_URGENT)).toBe("Imp. & Urgent");
    expect(Object.values(Eisen).map((eisen) => eisenIcon(eisen))).toHaveLength(
      new Set(Object.values(Eisen).map(eisenIcon)).size,
    );
    expect(eisenIcon(Eisen.URGENT)).toBe("🔥");
  });

  it("shortens important on a small screen", () => {
    expect(eisenName(Eisen.IMPORTANT, true)).toBe("Imp.");
    expect(eisenName(Eisen.URGENT, true)).toBe("Urgent");
  });

  it("orders regular first and important and urgent last", () => {
    expect(
      [
        Eisen.IMPORTANT_AND_URGENT,
        Eisen.URGENT,
        Eisen.REGULAR,
        Eisen.IMPORTANT,
      ].sort(compareEisen),
    ).toEqual([
      Eisen.REGULAR,
      Eisen.IMPORTANT,
      Eisen.URGENT,
      Eisen.IMPORTANT_AND_URGENT,
    ]);
  });
});
