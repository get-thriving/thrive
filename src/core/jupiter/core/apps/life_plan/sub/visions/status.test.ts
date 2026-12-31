import { VisionStatus } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { visionStatusLabel } from "#/core/apps/life_plan/sub/visions/status";

describe("visionStatusLabel", () => {
  it("names each status", () => {
    expect(visionStatusLabel(VisionStatus.ACTIVE)).toBe("Active");
    expect(visionStatusLabel(VisionStatus.DRAFT)).toBe("Draft");
    expect(visionStatusLabel(VisionStatus.OLD)).toBe("Old");
  });
});
