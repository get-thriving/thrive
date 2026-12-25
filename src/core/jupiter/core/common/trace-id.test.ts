import { describe, expect, it } from "vitest";

import { newTraceId } from "#/core/common/trace-id";

describe("newTraceId", () => {
  it("gives a new UUID every time", () => {
    const first = newTraceId();

    expect(first).toMatch(
      /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/u,
    );
    expect(newTraceId()).not.toBe(first);
  });
});
