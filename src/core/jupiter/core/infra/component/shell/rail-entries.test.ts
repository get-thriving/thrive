import { WorkspaceFeature } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  RAIL_ENTRIES,
  RAIL_MORE_GROUPS,
} from "#/core/infra/component/shell/rail-entries";

const ALL = [
  ...RAIL_ENTRIES,
  ...RAIL_MORE_GROUPS.flatMap((group) => group.entries),
];

describe("the rail", () => {
  it("starts at home, the only exact entry", () => {
    expect(RAIL_ENTRIES[0]).toMatchObject({ label: "Home", exact: true });
    expect(ALL.filter((entry) => entry.exact === true)).toHaveLength(1);
  });

  it("leads each entry once into the workspace, gated on real features", () => {
    const features = new Set<string>(Object.values(WorkspaceFeature));

    expect(new Set(ALL.map((entry) => entry.to)).size).toBe(ALL.length);
    expect(new Set(ALL.map((entry) => entry.label)).size).toBe(ALL.length);
    for (const entry of ALL) {
      expect(entry.to.startsWith("/app/workspace")).toBe(true);
      expect(entry.icon).toBeTruthy();
      for (const feature of entry.features ?? []) {
        expect(features.has(feature)).toBe(true);
      }
    }
  });
});
