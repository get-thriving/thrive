import type { Workspace } from "@jupiter/webapi-client";
import { NamedEntityTag, WorkspaceFeature } from "@jupiter/webapi-client";

import {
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

export function isWorkspaceFeatureAvailable(
  workspace: Workspace,
  feature: WorkspaceFeature,
): boolean {
  return workspace.feature_flags[feature];
}

export function inferEntityTagsForEnabledFeatures(
  workspace: Workspace,
  entityTags: Array<NamedEntityTag>,
): Array<NamedEntityTag> {
  // Keep in sync with python:core:infer_entity_tags_for_enabled_features
  const inferredEntityTags: Array<NamedEntityTag> = [];

  for (const entityTag of entityTags) {
    if (
      entityTag === NamedEntityTag.TODO_TASK &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.TODO_TASK)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.WORKING_MEM &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.WORKING_MEM)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.TIME_PLAN &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.TIME_PLANS)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.TIME_PLAN_ACTIVITY &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.TIME_PLANS)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.SCHEDULE_STREAM &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.SCHEDULE)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.SCHEDULE_EXPORT &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.SCHEDULE)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.SCHEDULE_EVENT_IN_DAY &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.SCHEDULE)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.SCHEDULE)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.HABIT &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.HABITS)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.HABIT_STACK &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.HABITS)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.CHORE &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.CHORES)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.CHORE_STACK &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.CHORES)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.BIG_PLAN &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.BIG_PLANS)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.BIG_PLAN_MILESTONE &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.BIG_PLANS)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.INITIATIVE &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.INITIATIVES)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.JOURNAL &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.JOURNALS)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.DOC &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.DOCS)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.VACATION &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.VACATIONS)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.TRAVEL_WISH &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.VACATIONS)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.ASPECT &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.LIFE_PLAN)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.CHAPTER &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.LIFE_PLAN)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.GOAL &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.LIFE_PLAN)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.VISION &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.LIFE_PLAN)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.SMART_LIST &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.SMART_LISTS)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.SMART_LIST_ITEM &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.SMART_LISTS)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.METRIC &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.METRICS)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.METRIC_ENTRY &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.METRICS)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.PERSON &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.PRM)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.CIRCLE &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.PRM)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.SLACK_TASK &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.SLACK_TASKS)
    ) {
      inferredEntityTags.push(entityTag);
    } else if (
      entityTag === NamedEntityTag.EMAIL_TASK &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.EMAIL_TASKS)
    ) {
      inferredEntityTags.push(entityTag);
    }
  }

  return inferredEntityTags;
}

export function inferSourcesForEnabledFeatures(
  workspace: Workspace,
  sources: Array<string>,
): Array<string> {
  // Keep in sync with python:core:infer_sources_for_enabled_features
  const inferredSources: Array<string> = [];

  for (const source of sources) {
    if (source === TODO_TASK) {
      inferredSources.push(source);
    } else if (
      source === WORKING_MEM_CLEANUP &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.WORKING_MEM)
    ) {
      inferredSources.push(source);
    } else if (
      source === TIME_PLAN &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.TIME_PLANS)
    ) {
      inferredSources.push(source);
    } else if (
      source === HABIT &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.HABITS)
    ) {
      inferredSources.push(source);
    } else if (
      source === CHORE &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.CHORES)
    ) {
      inferredSources.push(source);
    } else if (
      source === BIG_PLAN &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.BIG_PLANS)
    ) {
      inferredSources.push(source);
    } else if (
      source === JOURNAL &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.JOURNALS)
    ) {
      inferredSources.push(source);
    } else if (
      source === METRIC &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.METRICS)
    ) {
      inferredSources.push(source);
    } else if (
      source === PERSON_OCCASION &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.PRM)
    ) {
      inferredSources.push(source);
    } else if (
      source === PERSON_CATCH_UP &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.PRM)
    ) {
      inferredSources.push(source);
    } else if (
      source === SLACK_TASK &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.SLACK_TASKS)
    ) {
      inferredSources.push(source);
    } else if (
      source === EMAIL_TASK &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.EMAIL_TASKS)
    ) {
      inferredSources.push(source);
    } else if (
      source === LIFE_PLAN_EVAL &&
      isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.LIFE_PLAN)
    ) {
      inferredSources.push(source);
    }
  }

  return inferredSources;
}
