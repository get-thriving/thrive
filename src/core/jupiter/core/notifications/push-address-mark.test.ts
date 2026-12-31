import { afterEach, describe, expect, it, vi } from "vitest";

import { pushAddressMark } from "#/core/notifications/push-address-mark";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("pushAddressMark", () => {
  it("is the same for the same user and address, and hides both", () => {
    const mark = pushAddressMark("7", "web-push secret");

    expect(mark).toMatch(/^[0-9a-f]{16}$/u);
    expect(pushAddressMark("7", "web-push secret")).toBe(mark);
  });

  it("changes with either", () => {
    const mark = pushAddressMark("7", "web-push secret");

    expect(pushAddressMark("8", "web-push secret")).not.toBe(mark);
    expect(pushAddressMark("7", "web-push other")).not.toBe(mark);
  });

  it("works on a page that is not secure, as in the Android emulator", () => {
    vi.stubGlobal("crypto", {});

    expect(pushAddressMark("7", "web-push secret")).toHaveLength(16);
  });
});
