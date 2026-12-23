import { describe, expect, it } from "vitest";

import { newOrGenerateInstance } from "#/core/instance";

describe("newOrGenerateInstance", () => {
  it("keeps an instance that is given", () => {
    expect(newOrGenerateInstance("Main", "claude/some-branch")).toBe("Main");
  });

  it("makes one from the branch, every slash turned to dashes", () => {
    expect(newOrGenerateInstance("TO-FILL", "claude/a/b")).toBe("claude--a--b");
    expect(newOrGenerateInstance("TO-FILL", "main")).toBe("main");
  });
});
