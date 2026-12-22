import { describe, expect, it } from "vitest";

import { initialsOf } from "#/core/users/initials";

describe("initialsOf", () => {
  it("takes the first letters of the first and last names", () => {
    expect(initialsOf("Ada Lovelace")).toBe("AL");
    expect(initialsOf("Ada Augusta King Lovelace")).toBe("AL");
  });

  it("takes one letter of a single name", () => {
    expect(initialsOf("bob")).toBe("B");
  });

  it("is not thrown by spaces around or between the names", () => {
    expect(initialsOf("  carol   ann  ")).toBe("CA");
  });

  it("keeps a letter that is more than one code unit whole", () => {
    expect(initialsOf("Émile 𝒵ola")).toBe("É𝒵");
    expect(initialsOf("🙂 Smile")).toBe("🙂S");
  });

  it("stands in with a question mark for no name", () => {
    expect(initialsOf("")).toBe("?");
    expect(initialsOf("   ")).toBe("?");
  });
});
