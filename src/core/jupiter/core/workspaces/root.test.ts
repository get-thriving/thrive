import { NamedEntityTag, WorkspaceFeature } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES,
  BIG_PLAN,
  CHORE,
  EMAIL_TASK,
  HABIT,
  JOURNAL,
  LIFE_PLAN_EVAL,
  METRIC,
  PERSON_CATCH_UP,
  PERSON_OCCASION,
  SLACK_TASK,
  TIME_PLAN,
  TODO_TASK,
  WORKING_MEM_CLEANUP,
} from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import {
  inferEntityTagsForEnabledFeatures,
  inferSourcesForEnabledFeatures,
  isWorkspaceFeatureAvailable,
} from "#/core/workspaces/root";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const ALL_FEATURES = Object.values(WorkspaceFeature);

// What each feature brings, as the server pairs them.
const TAGS_OF: [WorkspaceFeature, NamedEntityTag[]][] = [
  [WorkspaceFeature.TODO_TASK, [NamedEntityTag.TODO_TASK]],
  [WorkspaceFeature.WORKING_MEM, [NamedEntityTag.WORKING_MEM]],
  [
    WorkspaceFeature.TIME_PLANS,
    [NamedEntityTag.TIME_PLAN, NamedEntityTag.TIME_PLAN_ACTIVITY],
  ],
  [
    WorkspaceFeature.SCHEDULE,
    [
      NamedEntityTag.SCHEDULE_STREAM,
      NamedEntityTag.SCHEDULE_EXPORT,
      NamedEntityTag.SCHEDULE_EVENT_IN_DAY,
      NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS,
    ],
  ],
  [WorkspaceFeature.HABITS, [NamedEntityTag.HABIT, NamedEntityTag.HABIT_STACK]],
  [WorkspaceFeature.CHORES, [NamedEntityTag.CHORE, NamedEntityTag.CHORE_STACK]],
  [
    WorkspaceFeature.BIG_PLANS,
    [NamedEntityTag.BIG_PLAN, NamedEntityTag.BIG_PLAN_MILESTONE],
  ],
  [WorkspaceFeature.INITIATIVES, [NamedEntityTag.INITIATIVE]],
  [WorkspaceFeature.JOURNALS, [NamedEntityTag.JOURNAL]],
  [WorkspaceFeature.DOCS, [NamedEntityTag.DOC]],
  [
    WorkspaceFeature.VACATIONS,
    [NamedEntityTag.VACATION, NamedEntityTag.TRAVEL_WISH],
  ],
  [
    WorkspaceFeature.LIFE_PLAN,
    [
      NamedEntityTag.ASPECT,
      NamedEntityTag.CHAPTER,
      NamedEntityTag.GOAL,
      NamedEntityTag.VISION,
    ],
  ],
  [
    WorkspaceFeature.SMART_LISTS,
    [NamedEntityTag.SMART_LIST, NamedEntityTag.SMART_LIST_ITEM],
  ],
  [
    WorkspaceFeature.METRICS,
    [NamedEntityTag.METRIC, NamedEntityTag.METRIC_ENTRY],
  ],
  [WorkspaceFeature.PRM, [NamedEntityTag.PERSON, NamedEntityTag.CIRCLE]],
  [WorkspaceFeature.SLACK_TASKS, [NamedEntityTag.SLACK_TASK]],
  [WorkspaceFeature.EMAIL_TASKS, [NamedEntityTag.EMAIL_TASK]],
];

const SOURCES_OF: [WorkspaceFeature, string[]][] = [
  [WorkspaceFeature.WORKING_MEM, [WORKING_MEM_CLEANUP]],
  [WorkspaceFeature.TIME_PLANS, [TIME_PLAN]],
  [WorkspaceFeature.HABITS, [HABIT]],
  [WorkspaceFeature.CHORES, [CHORE]],
  [WorkspaceFeature.BIG_PLANS, [BIG_PLAN]],
  [WorkspaceFeature.JOURNALS, [JOURNAL]],
  [WorkspaceFeature.METRICS, [METRIC]],
  [WorkspaceFeature.PRM, [PERSON_OCCASION, PERSON_CATCH_UP]],
  [WorkspaceFeature.SLACK_TASKS, [SLACK_TASK]],
  [WorkspaceFeature.EMAIL_TASKS, [EMAIL_TASK]],
  [WorkspaceFeature.LIFE_PLAN, [LIFE_PLAN_EVAL]],
];

describe("workspace features", () => {
  it("says whether a feature is open", () => {
    const workspace = aWorkspace([WorkspaceFeature.DOCS]);

    expect(isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.DOCS)).toBe(
      false,
    );
    expect(
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.HABITS),
    ).toBe(true);
  });

  it("keeps the kinds of entity of the open features", () => {
    const allTags = Object.values(NamedEntityTag);
    for (const [feature, tags] of TAGS_OF) {
      expect(
        inferEntityTagsForEnabledFeatures(aWorkspace([feature]), allTags),
      ).toEqual(
        allTags.filter((tag) => !tags.includes(tag) && isFeatured(tag)),
      );
      expect(
        sorted(
          inferEntityTagsForEnabledFeatures(
            aWorkspace(ALL_FEATURES.filter((it) => it !== feature)),
            allTags,
          ),
        ),
      ).toEqual(sorted(tags));
    }
  });

  it("keeps the sources of inbox tasks of the open features, todos always", () => {
    const allSources = [...ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES];
    expect(
      inferSourcesForEnabledFeatures(aWorkspace(ALL_FEATURES), allSources),
    ).toEqual([TODO_TASK]);
    for (const [feature, sources] of SOURCES_OF) {
      expect(
        sorted(
          inferSourcesForEnabledFeatures(
            aWorkspace(ALL_FEATURES.filter((it) => it !== feature)),
            allSources,
          ),
        ),
      ).toEqual(sorted([TODO_TASK, ...sources]));
    }
  });
});

function isFeatured(tag: NamedEntityTag): boolean {
  return TAGS_OF.some(([, tags]) => tags.includes(tag));
}

function sorted<T>(items: T[]): T[] {
  return [...items].sort();
}
