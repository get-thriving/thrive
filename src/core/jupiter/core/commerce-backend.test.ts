import { Hosting, JupiterCommerceBackend } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { checkedCommerceBackend } from "#/core/commerce-backend";

describe("checkedCommerceBackend", () => {
  it("is noop when nothing was set", () => {
    for (const hosting of Object.values(Hosting)) {
      expect(checkedCommerceBackend(undefined, hosting)).toBe(
        JupiterCommerceBackend.NOOP,
      );
      expect(checkedCommerceBackend("", hosting)).toBe(
        JupiterCommerceBackend.NOOP,
      );
    }
  });

  it("allows noop everywhere", () => {
    for (const hosting of Object.values(Hosting)) {
      expect(checkedCommerceBackend("noop", hosting)).toBe(
        JupiterCommerceBackend.NOOP,
      );
    }
  });

  it("allows stripe where it can sell", () => {
    expect(checkedCommerceBackend("stripe", Hosting.HOSTED_GLOBAL)).toBe(
      JupiterCommerceBackend.STRIPE,
    );
    expect(checkedCommerceBackend("stripe", Hosting.LOCAL)).toBe(
      JupiterCommerceBackend.STRIPE,
    );
  });

  it("refuses stripe on a self-hosted instance", () => {
    expect(() => checkedCommerceBackend("stripe", Hosting.SELF_HOSTED)).toThrow(
      /not allowed on a self-hosted instance/,
    );
  });

  it("refuses something that is not a backend", () => {
    expect(() =>
      checkedCommerceBackend("paypal", Hosting.HOSTED_GLOBAL),
    ).toThrow(/Invalid COMMERCE 'paypal'/);
  });
});
