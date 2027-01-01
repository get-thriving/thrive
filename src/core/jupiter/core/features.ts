import {
  DocsHelpSubject,
  FeatureControl,
  UserFeature,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

export function userFeatureName(feature: UserFeature): string {
  switch (feature) {
    case UserFeature.GAMIFICATION:
      return "Gamification";
  }
}

export function userFeatureToDocsHelpSubject(
  feature: UserFeature,
): DocsHelpSubject {
  switch (feature) {
    case UserFeature.GAMIFICATION:
      return DocsHelpSubject.GAMIFICATION;
  }
}

/** The name of the app of the feature, as the rail and the settings have it. */
export function workspaceFeatureName(feature: WorkspaceFeature): string {
  switch (feature) {
    case WorkspaceFeature.TODO_TASK:
      return "Todos";
    case WorkspaceFeature.WORKING_MEM:
      return "Working Mem";
    case WorkspaceFeature.TIME_PLANS:
      return "Time Plans";
    case WorkspaceFeature.SCHEDULE:
      return "Calendar";
    case WorkspaceFeature.HABITS:
      return "Habits";
    case WorkspaceFeature.CHORES:
      return "Chores";
    case WorkspaceFeature.BIG_PLANS:
      return "Big Plans";
    case WorkspaceFeature.INITIATIVES:
      return "Initiatives";
    case WorkspaceFeature.JOURNALS:
      return "Journals";
    case WorkspaceFeature.DOCS:
      return "Docs";
    case WorkspaceFeature.VACATIONS:
      return "Vacations";
    case WorkspaceFeature.LIFE_PLAN:
      return "Life Plan";
    case WorkspaceFeature.SMART_LISTS:
      return "Smart Lists";
    case WorkspaceFeature.METRICS:
      return "Metrics";
    case WorkspaceFeature.PRM:
      return "PRM";
    case WorkspaceFeature.SLACK_TASKS:
      return "Slack Tasks";
    case WorkspaceFeature.EMAIL_TASKS:
      return "Email Tasks";
  }
}

export function featureControlImpliesReadonly(
  featureControl: FeatureControl,
): boolean {
  return featureControl !== FeatureControl.USER;
}
