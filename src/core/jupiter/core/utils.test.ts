import { Hosting } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { getPublicName, measureText } from "#/core/utils";

describe("measureText", () => {
  it("adds up the widths of the letters, at the font size", () => {
    expect(measureText("", 12)).toBe(0);
    expect(measureText("ii", 10)).toBeCloseTo(2 * 0.221875 * 10);
    expect(measureText("W", 10)).toBeGreaterThan(measureText("i", 10));
  });

  it("guesses at letters it has no width for", () => {
    expect(measureText("é", 1)).toBeCloseTo(0.5279276315789471);
  });
});

describe("getPublicName", () => {
  const props = { publicName: "Thrive", instance: "home" };

  it("adds the instance for a self-hosted one only", () => {
    expect(getPublicName({ ...props, hosting: Hosting.SELF_HOSTED })).toBe(
      "Thrive - home",
    );
    expect(getPublicName({ ...props, hosting: Hosting.HOSTED_GLOBAL })).toBe(
      "Thrive",
    );
    expect(getPublicName({ ...props, hosting: Hosting.LOCAL })).toBe("Thrive");
  });
});
