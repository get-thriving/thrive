import { Hosting, JupiterNotificationsBackend } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { checkedNotificationsBackend } from "#/core/notifications/notifications-backend";

describe("checkedNotificationsBackend", () => {
  it("is noop when nothing was set", () => {
    for (const hosting of Object.values(Hosting)) {
      expect(checkedNotificationsBackend(undefined, hosting)).toBe(
        JupiterNotificationsBackend.NOOP,
      );
      expect(checkedNotificationsBackend("", hosting)).toBe(
        JupiterNotificationsBackend.NOOP,
      );
    }
  });

  it("allows noop everywhere", () => {
    for (const hosting of Object.values(Hosting)) {
      expect(checkedNotificationsBackend("noop", hosting)).toBe(
        JupiterNotificationsBackend.NOOP,
      );
    }
  });

  it("allows push where it can send", () => {
    expect(checkedNotificationsBackend("push", Hosting.HOSTED_GLOBAL)).toBe(
      JupiterNotificationsBackend.PUSH,
    );
    expect(checkedNotificationsBackend("push", Hosting.LOCAL)).toBe(
      JupiterNotificationsBackend.PUSH,
    );
  });

  it("refuses push on a self-hosted instance", () => {
    expect(() =>
      checkedNotificationsBackend("push", Hosting.SELF_HOSTED),
    ).toThrow(/not allowed on a self-hosted instance/);
  });

  it("refuses something that is not a backend", () => {
    expect(() =>
      checkedNotificationsBackend("pigeon", Hosting.HOSTED_GLOBAL),
    ).toThrow(/Invalid NOTIFICATIONS 'pigeon'/);
  });
});
