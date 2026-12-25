import { describe, expect, it } from "vitest";

import { FEATURE_GROUPS } from "~/components/feature-groups";

describe("the feature groups", () => {
  it("each have features, and no two of anything share a name", () => {
    const labels = FEATURE_GROUPS.map((group) => group.label);
    const names = FEATURE_GROUPS.flatMap((group) =>
      group.features.map((feature) => feature.name),
    );

    expect(new Set(labels).size).toBe(labels.length);
    expect(new Set(names).size).toBe(names.length);
    for (const group of FEATURE_GROUPS) {
      expect(group.features.length, group.label).toBeGreaterThan(0);
    }
  });

  it("describe each feature in a sentence", () => {
    for (const feature of FEATURE_GROUPS.flatMap((group) => group.features)) {
      expect(feature.description, feature.name).toMatch(/^[A-Z].*\.$/u);
    }
  });
});
