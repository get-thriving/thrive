import { WorkspaceFeature } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { NEW_ENTITY_CATALOG } from "#/core/infra/component/shell/new-entity-catalog";

describe("NEW_ENTITY_CATALOG", () => {
  it("gates each app on its features, and core and access on none", () => {
    const features = new Set<string>(Object.values(WorkspaceFeature));

    for (const group of NEW_ENTITY_CATALOG) {
      expect(group.entries.length).toBeGreaterThan(0);
      for (const feature of group.features ?? []) {
        expect(features.has(feature)).toBe(true);
      }
    }
    expect(
      NEW_ENTITY_CATALOG.filter((group) => group.features === undefined).map(
        (group) => group.title,
      ),
    ).toEqual(["Core", "Home and access"]);
  });
});
