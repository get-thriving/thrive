import { describe, expect, it } from "vitest";

import { aDateSchema } from "#/core/common/adate-schema";

describe("a date in a query", () => {
  it.each(["2026-06-15", "2024-02-29"])("takes %s", (value) => {
    expect(aDateSchema.parse(value)).toBe(value);
  });

  it.each([
    "x2026-06-15",
    "2026-06-15y",
    "2026-06-15T09:00:00Z",
    "2026-6-15",
    "2026-13-01",
    "2025-02-29",
    "",
  ])("refuses %s", (value) => {
    expect(aDateSchema.safeParse(value).success).toBe(false);
  });
});
