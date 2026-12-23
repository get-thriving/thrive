import { describe, expect, it } from "vitest";

import { compareIsKey } from "#/core/common/is-key";

describe("compareIsKey", () => {
  it("puts the key ones first", () => {
    expect([false, true, false, true].sort(compareIsKey)).toEqual([
      true,
      true,
      false,
      false,
    ]);
    expect(compareIsKey(true, true)).toBe(0);
    expect(compareIsKey(false, false)).toBe(0);
  });
});
