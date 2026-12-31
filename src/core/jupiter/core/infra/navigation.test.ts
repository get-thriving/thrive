import { describe, expect, it } from "vitest";

import { newURLParams } from "#/core/infra/navigation";

describe("newURLParams", () => {
  it("sets the keys on a copy of the query", () => {
    const query = new URLSearchParams("a=1&b=2");

    const updated = newURLParams(query, "a", "9", "c", "3");

    expect(updated.toString()).toBe("a=9&b=2&c=3");
    expect(query.toString()).toBe("a=1&b=2");
  });
});
