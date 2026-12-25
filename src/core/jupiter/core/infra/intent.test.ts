import { describe, expect, it } from "vitest";

import { getIntent, makeIntent } from "#/core/infra/intent";

describe("intents", () => {
  it("round trips an intent with or without args", () => {
    expect(makeIntent("archive")).toBe("archive");
    expect(getIntent(makeIntent("archive"))).toEqual({
      intent: "archive",
      args: undefined,
    });
    const serialized = makeIntent("move-up", { refId: "5" });
    expect(serialized).toBe('move-up:{"refId":"5"}');
    expect(getIntent<{ refId: string }>(serialized)).toEqual({
      intent: "move-up",
      args: { refId: "5" },
    });
  });

  it("refuses what is not an intent", () => {
    expect(() => getIntent("")).toThrow("Can't parse intent");
    expect(() => getIntent("Archive")).toThrow("Can't parse intent");
    expect(() => getIntent("a")).toThrow("Can't parse intent");
    expect(() => getIntent("move:{")).toThrow();
  });
});
