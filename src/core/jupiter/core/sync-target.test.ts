import { SyncTarget } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { syncTargetName } from "#/core/sync-target";

describe("syncTargetName", () => {
  it("names every sync target, each differently", () => {
    const names = Object.values(SyncTarget).map(syncTargetName);

    expect(names.every((name) => name.length > 0)).toBe(true);
    expect(new Set(names).size).toBe(names.length);
    expect(syncTargetName(SyncTarget.LIFE_PLAN_EVAL)).toBe("Life Plan Eval");
  });
});
