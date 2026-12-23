import { describe, expect, it } from "vitest";

import * as names from "#/core/infra/names";

describe("names", () => {
  it("gives every cookie and header a name of its own", () => {
    const values = Object.values(names);

    expect(new Set(values).size).toBe(values.length);
    expect(
      values.filter((it) => it.startsWith("X-Jupiter-")).length,
    ).toBeGreaterThan(0);
  });
});
