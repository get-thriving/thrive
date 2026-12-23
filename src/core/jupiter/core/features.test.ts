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
  workspaceFeatureToDocsHelpSubject,
} from "#/core/features";

describe("features", () => {
  it("names the user's features and points at their docs", () => {
    expect(userFeatureName(UserFeature.GAMIFICATION)).toBe("Gamification");
    expect(userFeatureToDocsHelpSubject(UserFeature.GAMIFICATION)).toBe(
      DocsHelpSubject.GAMIFICATION,
    );
  });

  it("names every workspace feature and gives each its own docs", () => {
    const features = Object.values(WorkspaceFeature);
    const names = features.map(workspaceFeatureName);
    const subjects = features.map(workspaceFeatureToDocsHelpSubject);

    expect(new Set(names).size).toBe(features.length);
    expect(new Set(subjects).size).toBe(features.length);
    expect(workspaceFeatureName(WorkspaceFeature.PRM)).toBe(
      "Personal Relationships Management",
    );
    expect(workspaceFeatureToDocsHelpSubject(WorkspaceFeature.TODO_TASK)).toBe(
      DocsHelpSubject.TODOS,
    );
  });

  it("lets the user change only a feature the user controls", () => {
    expect(
      Object.values(FeatureControl).filter(
        (control) => !featureControlImpliesReadonly(control),
      ),
    ).toEqual([FeatureControl.USER]);
  });
});
