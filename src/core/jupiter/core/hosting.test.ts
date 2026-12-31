import { Hosting } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { hasInvites, hasOpenSignUp } from "#/core/hosting";

describe("hasOpenSignUp", () => {
  it("is for hosted and local", () => {
    expect(hasOpenSignUp(Hosting.HOSTED_GLOBAL)).toBe(true);
    expect(hasOpenSignUp(Hosting.LOCAL)).toBe(true);
  });

  it("is not for self-hosted", () => {
    expect(hasOpenSignUp(Hosting.SELF_HOSTED)).toBe(false);
  });
});

describe("hasInvites", () => {
  it("is for self-hosted and local", () => {
    expect(hasInvites(Hosting.SELF_HOSTED)).toBe(true);
    expect(hasInvites(Hosting.LOCAL)).toBe(true);
  });

  it("is not for hosted", () => {
    expect(hasInvites(Hosting.HOSTED_GLOBAL)).toBe(false);
  });
});
