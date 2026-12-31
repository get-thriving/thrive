import {
  DocsHelpSubject,
  FeatureControl,
  UserFeature,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  featureControlImpliesReadonly,
  userFeatureName,
  userFeatureToDocsHelpSubject,
  workspaceFeatureName,
} from "#/core/features";
import { RAIL_ENTRIES } from "#/core/infra/component/shell/rail-entries";

describe("features", () => {
  it("names the user's features and points at their docs", () => {
    expect(userFeatureName(UserFeature.GAMIFICATION)).toBe("Gamification");
    expect(userFeatureToDocsHelpSubject(UserFeature.GAMIFICATION)).toBe(
      DocsHelpSubject.GAMIFICATION,
    );
  });

  it("names every workspace feature as the rail names its app", () => {
    for (const feature of Object.values(WorkspaceFeature)) {
      const app = RAIL_ENTRIES.find((e) => e.features?.includes(feature));

      expect(workspaceFeatureName(feature)).toBe(app?.label);
    }
  });

  it("lets the user change only a feature the user controls", () => {
    expect(
      Object.values(FeatureControl).filter(
        (control) => !featureControlImpliesReadonly(control),
      ),
    ).toEqual([FeatureControl.USER]);
  });
});
