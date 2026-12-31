import { describe, expect, it } from "vitest";

import { isNotified } from "#/core/notifications/is-notified";

describe("isNotified", () => {
  it.each([
    [true, true, true],
    [true, false, false],
    [false, true, false],
  ])("for on %s and connected %s is %s", (is_on, is_connected, expected) => {
    expect(isNotified({ is_on, is_connected })).toBe(expected);
  });
});
