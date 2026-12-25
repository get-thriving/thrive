import { KeyboardAction } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { strataKeyConflict } from "#/core/infra/strata/strata-key-conflict";
import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";

describe("strataKeyConflict", () => {
  it("is the action that has the key already", () => {
    expect(
      strataKeyConflict(DEFAULT_KEY_BINDINGS, KeyboardAction.NEXT, "k"),
    ).toBe(KeyboardAction.PREVIOUS);
  });

  it("is nothing for a free key, or the action's own", () => {
    expect(
      strataKeyConflict(DEFAULT_KEY_BINDINGS, KeyboardAction.NEXT, "Shift+x"),
    ).toBeNull();
    expect(
      strataKeyConflict(DEFAULT_KEY_BINDINGS, KeyboardAction.NEXT, "j"),
    ).toBeNull();
  });
});
