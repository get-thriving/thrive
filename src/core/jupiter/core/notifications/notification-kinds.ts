import {
  NotificationKind,
  UserFeature,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

import type { TopLevelInfo } from "#/core/infra/top-level-context";
import { isUserFeatureAvailable } from "#/core/users/root";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

/** The nudges there are, in the order of the day they come in. */
const NOTIFICATION_KINDS = [
  NotificationKind.HABITS_OF_THE_DAY,
  NotificationKind.STREAK_LAST_CALL,
];

export function notificationKindName(kind: NotificationKind): string {
  switch (kind) {
    case NotificationKind.HABITS_OF_THE_DAY:
      return "Habits of the day";
    case NotificationKind.STREAK_LAST_CALL:
      return "Streak last call";
  }
}

/** When it comes, for someone deciding whether they want it. */
export function notificationKindHelp(kind: NotificationKind): string {
  switch (kind) {
    case NotificationKind.HABITS_OF_THE_DAY:
      return "In the evening, if some of today's habits are not done yet.";
    case NotificationKind.STREAK_LAST_CALL:
      return "Later on, if a streak of 3 days or more is about to end.";
  }
}

/** The nudges the user can get at all, with the features they use. */
export function availableNotificationKinds(
  info: Pick<TopLevelInfo, "user" | "workspace">,
): NotificationKind[] {
  return NOTIFICATION_KINDS.filter((kind) => {
    switch (kind) {
      case NotificationKind.HABITS_OF_THE_DAY:
        return isWorkspaceFeatureAvailable(
          info.workspace,
          WorkspaceFeature.HABITS,
        );
      case NotificationKind.STREAK_LAST_CALL:
        return isUserFeatureAvailable(info.user, UserFeature.GAMIFICATION);
    }
  });
}
