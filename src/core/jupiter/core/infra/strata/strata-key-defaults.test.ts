import { KeyboardAction } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";

describe("DEFAULT_KEY_BINDINGS", () => {
  it("gives every action a key, and no key to two", () => {
    const keys = Object.values(DEFAULT_KEY_BINDINGS);

    expect(Object.keys(DEFAULT_KEY_BINDINGS).sort()).toEqual(
      Object.values(KeyboardAction).sort(),
    );
    expect(new Set(keys).size).toBe(keys.length);
  });
});
