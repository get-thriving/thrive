import type { Timestamp, Vision } from "@jupiter/webapi-client";
import { VisionStatus } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  isVisionActivable,
  isVisionEditable,
  sortVisionsNaturally,
} from "#/core/apps/life_plan/sub/visions/root";

function vision(name: string, status: VisionStatus, created: string): Vision {
  return {
    name,
    status,
    created_time: created as Timestamp,
  } as unknown as Vision;
}

describe("visions", () => {
  it("sorts the active one first, then drafts, then old ones, each oldest first", () => {
    const visions = [
      vision("old", VisionStatus.OLD, "2020-01-01T00:00:00Z"),
      vision("late draft", VisionStatus.DRAFT, "2026-05-01T00:00:00Z"),
      vision("early draft", VisionStatus.DRAFT, "2026-01-01T00:00:00Z"),
      vision("active", VisionStatus.ACTIVE, "2025-01-01T00:00:00Z"),
    ];

    expect(sortVisionsNaturally(visions).map((it) => it.name)).toEqual([
      "active",
      "early draft",
      "late draft",
      "old",
    ]);
    expect(visions[0].name).toBe("old");
  });

  it("lets only a draft be edited or made the active one", () => {
    for (const status of Object.values(VisionStatus)) {
      const it = vision("v", status, "2026-01-01T00:00:00Z");
      expect(isVisionEditable(it)).toBe(status === VisionStatus.DRAFT);
      expect(isVisionActivable(it)).toBe(status === VisionStatus.DRAFT);
    }
  });
});
