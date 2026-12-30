import { describe, expect, it } from "vitest";

import { pushAddressMark } from "#/core/notifications/push-address-mark";

describe("pushAddressMark", () => {
  it("is the same for the same user and address, and hides both", async () => {
    const mark = await pushAddressMark("7", "web-push secret");

    expect(mark).toMatch(/^[0-9a-f]{64}$/u);
    expect(await pushAddressMark("7", "web-push secret")).toBe(mark);
  });

  it("changes with either", async () => {
    const mark = await pushAddressMark("7", "web-push secret");

    expect(await pushAddressMark("8", "web-push secret")).not.toBe(mark);
    expect(await pushAddressMark("7", "web-push other")).not.toBe(mark);
  });
});
