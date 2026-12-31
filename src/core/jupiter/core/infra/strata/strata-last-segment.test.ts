import { describe, expect, it } from "vitest";

import { strataLastSegment } from "#/core/infra/strata/strata-last-segment";

describe("strataLastSegment", () => {
  it("is the last part of the path, past any trailing slash", () => {
    expect(strataLastSegment("/app/workspace/apps/habits/3")).toBe("3");
    expect(strataLastSegment("/app/workspace/apps/habits/3/")).toBe("3");
    expect(strataLastSegment("/")).toBe("");
  });
});
