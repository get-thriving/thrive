import { Env } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { isDevelopment, isLocal } from "#/core/env";

describe("environments", () => {
  it("counts everything but production as development", () => {
    expect(isDevelopment(Env.LOCAL)).toBe(true);
    expect(isDevelopment(Env.STAGING)).toBe(true);
    expect(isDevelopment(Env.PRODUCTION)).toBe(false);
  });

  it("knows the local one", () => {
    expect(isLocal(Env.LOCAL)).toBe(true);
    expect(isLocal(Env.STAGING)).toBe(false);
  });
});
