import { describe, expect, it } from "vitest";

import { CheckboxAsBoolean } from "#/core/infra/form-checkbox";

describe("CheckboxAsBoolean", () => {
  it("is true when checked and false otherwise", () => {
    expect(CheckboxAsBoolean.parse("on")).toBe(true);
    expect(CheckboxAsBoolean.parse(undefined)).toBe(false);
    expect(CheckboxAsBoolean.parse("off")).toBe(false);
  });
});
