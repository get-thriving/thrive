import { describe, expect, it } from "vitest";

import { StrataCommandKind } from "#/core/infra/component/layout/strata-command-kind";

describe("StrataCommandKind", () => {
  it("names each kind of command once", () => {
    const values = Object.values(StrataCommandKind);

    expect(new Set(values).size).toBe(values.length);
    expect(values).toContain("position");
  });
});
