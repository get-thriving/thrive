import { describe, expect, it } from "vitest";

import { strataLabelOf } from "#/core/infra/strata/strata-label-of";

describe("strataLabelOf", () => {
  it("is the label a handle declares, text or function", () => {
    const label = () => "Habit";

    expect(strataLabelOf({ label: "Habits" })).toBe("Habits");
    expect(strataLabelOf({ label })).toBe(label);
  });

  it("is null for a handle without one, or with one of the wrong kind", () => {
    expect(strataLabelOf(undefined)).toBeNull();
    expect(strataLabelOf(null)).toBeNull();
    expect(strataLabelOf({})).toBeNull();
    expect(strataLabelOf({ label: 3 })).toBeNull();
  });
});
