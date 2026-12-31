import { describe, expect, it } from "vitest";

import { avatarColorOf } from "#/core/users/avatar-color";

describe("avatarColorOf", () => {
  it("gives the same colour for the same name", () => {
    expect(avatarColorOf("Ada Lovelace")).toBe(avatarColorOf("Ada Lovelace"));
  });

  it("gives a colour as a hex code", () => {
    expect(avatarColorOf("Bob")).toMatch(/^#[0-9a-f]{6}$/u);
    expect(avatarColorOf("")).toMatch(/^#[0-9a-f]{6}$/u);
  });

  it("spreads names over several colours", () => {
    const names = ["Ada", "Bob", "Carol", "Dan", "Eve", "Fay", "Gus", "Hal"];
    expect(new Set(names.map(avatarColorOf)).size).toBeGreaterThan(3);
  });
});
