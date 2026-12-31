import { KeyboardAction } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { STRATA_KEY_ACTION_GROUPS } from "#/core/infra/strata/strata-key-action-info";

describe("STRATA_KEY_ACTION_GROUPS", () => {
  it("lists every action once, with a label", () => {
    const actions = STRATA_KEY_ACTION_GROUPS.flatMap((group) => group.actions);

    expect(actions.map((it) => it.action).sort()).toEqual(
      Object.values(KeyboardAction).sort(),
    );
    expect(actions.every((it) => it.label.trim() !== "")).toBe(true);
  });
});
