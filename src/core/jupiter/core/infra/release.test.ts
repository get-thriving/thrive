import { AppDistribution, AppDistributionState } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { RELEASE_MANIFEST_SCHEMA } from "#/core/infra/release";

describe("RELEASE_MANIFEST_SCHEMA", () => {
  it("reads a manifest of distributions and their states", () => {
    const distribution = Object.values(AppDistribution)[0];
    const state = Object.values(AppDistributionState)[0];

    expect(RELEASE_MANIFEST_SCHEMA.parse({ [distribution]: state })).toEqual({
      [distribution]: state,
    });
    expect(
      RELEASE_MANIFEST_SCHEMA.safeParse({ [distribution]: "shipped-to-mars" })
        .success,
    ).toBe(false);
  });
});
