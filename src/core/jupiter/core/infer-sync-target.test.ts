import {
  SyncTarget,
  UserFeature,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { inferSyncTargetsForEnabledFeatures } from "#/core/infer-sync-target";
import { aUser } from "#/core/users/testing/user";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const ALL_TARGETS = Object.values(SyncTarget);
const ALL_FEATURES = Object.values(WorkspaceFeature);

// The workspace feature each sync target needs, as the server pairs them.
const NEEDS: [WorkspaceFeature, SyncTarget[]][] = [
  [WorkspaceFeature.TODO_TASK, [SyncTarget.TODO_TASKS]],
  [WorkspaceFeature.WORKING_MEM, [SyncTarget.WORKING_MEM]],
  [WorkspaceFeature.TIME_PLANS, [SyncTarget.TIME_PLANS]],
  [WorkspaceFeature.SCHEDULE, [SyncTarget.SCHEDULE]],
  [WorkspaceFeature.HABITS, [SyncTarget.HABITS]],
  [WorkspaceFeature.CHORES, [SyncTarget.CHORES]],
  [WorkspaceFeature.BIG_PLANS, [SyncTarget.BIG_PLANS]],
  [WorkspaceFeature.INITIATIVES, [SyncTarget.INITIATIVES]],
  [WorkspaceFeature.JOURNALS, [SyncTarget.JOURNALS]],
  [WorkspaceFeature.DOCS, [SyncTarget.DOCS]],
  [WorkspaceFeature.VACATIONS, [SyncTarget.VACATIONS]],
  [
    WorkspaceFeature.LIFE_PLAN,
    [
      SyncTarget.ASPECTS,
      SyncTarget.CHAPTERS,
      SyncTarget.GOALS,
      SyncTarget.MILESTONES,
      SyncTarget.VISIONS,
      SyncTarget.LIFE_PLAN_EVAL,
    ],
  ],
  [
    WorkspaceFeature.PRM,
    [SyncTarget.PERSONS, SyncTarget.OCCASIONS, SyncTarget.CIRCLES],
  ],
  [WorkspaceFeature.SMART_LISTS, [SyncTarget.SMART_LISTS]],
  [WorkspaceFeature.METRICS, [SyncTarget.METRICS]],
  [WorkspaceFeature.SLACK_TASKS, [SyncTarget.SLACK_TASKS]],
  [WorkspaceFeature.EMAIL_TASKS, [SyncTarget.EMAIL_TASKS]],
];

function sorted<T>(items: T[]): T[] {
  return [...items].sort();
}

describe("inferSyncTargetsForEnabledFeatures", () => {
  it("keeps every sync target when everything is open", () => {
    expect(
      inferSyncTargetsForEnabledFeatures(aUser(), aWorkspace(), ALL_TARGETS),
    ).toEqual(ALL_TARGETS);
  });

  it("keeps the sync targets of each workspace feature", () => {
    const noGamification = aUser({
      feature_flags: { [UserFeature.GAMIFICATION]: false },
    });
    for (const [feature, targets] of NEEDS) {
      expect(
        sorted(
          inferSyncTargetsForEnabledFeatures(
            noGamification,
            aWorkspace(ALL_FEATURES.filter((it) => it !== feature)),
            ALL_TARGETS,
          ),
        ),
      ).toEqual(sorted(targets));
    }
  });

  it("keeps gamification by the user's feature, not the workspace's", () => {
    expect(
      inferSyncTargetsForEnabledFeatures(
        aUser(),
        aWorkspace(ALL_FEATURES),
        ALL_TARGETS,
      ),
    ).toEqual([SyncTarget.GAMIFICATION]);
  });
});
