import { Hosting, Universe } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { effectiveHosting, getHosting } from "#/core/universe";

const THRIVE = "thrive" as Universe;
const DEV = "dev" as Universe;
const MINE = "my-company" as Universe;

describe("getHosting", () => {
  it("is hosted for thrive, local for dev and self-hosted for the rest", () => {
    expect(getHosting(THRIVE)).toBe(Hosting.HOSTED_GLOBAL);
    expect(getHosting(DEV)).toBe(Hosting.LOCAL);
    expect(getHosting(MINE)).toBe(Hosting.SELF_HOSTED);
  });
});

describe("effectiveHosting", () => {
  it("is what the universe says when nothing was set", () => {
    expect(effectiveHosting(DEV, undefined)).toBe(Hosting.LOCAL);
    expect(effectiveHosting(DEV, "")).toBe(Hosting.LOCAL);
    expect(effectiveHosting(MINE, undefined)).toBe(Hosting.SELF_HOSTED);
  });

  it("is what it was set to, whatever the universe says", () => {
    for (const hosting of Object.values(Hosting)) {
      expect(effectiveHosting(DEV, hosting)).toBe(hosting);
    }
  });

  it("refuses something that is not a hosting", () => {
    expect(() => effectiveHosting(DEV, "hosted")).toThrow(/Invalid HOSTING/);
  });
});
