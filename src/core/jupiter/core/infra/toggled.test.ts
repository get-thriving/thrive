import { describe, expect, it } from "vitest";

import { toggled } from "#/core/infra/toggled";

describe("toggled", () => {
  it("puts in what is not in, and takes out what is", () => {
    const refIds = new Set(["1"]);

    expect(toggled(refIds, "2")).toEqual(new Set(["1", "2"]));
    expect(toggled(refIds, "1")).toEqual(new Set());
    expect(refIds).toEqual(new Set(["1"]));
  });
});
