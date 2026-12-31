import {
  NotificationKind,
  UserFeature,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  availableNotificationKinds,
  notificationKindHelp,
  notificationKindName,
} from "#/core/notifications/notification-kinds";
import { aUser } from "#/core/users/testing/user";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const HABITS = NotificationKind.HABITS_OF_THE_DAY;
const STREAK = NotificationKind.STREAK_LAST_CALL;

function availableWith(habits: boolean, gamification: boolean) {
  const user = aUser();
  const workspace = aWorkspace();
  return availableNotificationKinds({
    user: {
      ...user,
      feature_flags: {
        ...user.feature_flags,
        [UserFeature.GAMIFICATION]: gamification,
      },
    },
    workspace: {
      ...workspace,
      feature_flags: {
        ...workspace.feature_flags,
        [WorkspaceFeature.HABITS]: habits,
      },
    },
  });
}

describe("the kinds of notification", () => {
  it("are the ones of the features in use", () => {
    expect(availableWith(true, true)).toEqual([HABITS, STREAK]);
    expect(availableWith(true, false)).toEqual([HABITS]);
    expect(availableWith(false, true)).toEqual([STREAK]);
    expect(availableWith(false, false)).toEqual([]);
  });

  it("each say what they are and when they come", () => {
    expect(notificationKindName(HABITS)).toBe("Habits of the day");
    expect(notificationKindHelp(HABITS)).toMatch(/habits are not done/u);
    expect(notificationKindName(STREAK)).toBe("Streak last call");
    expect(notificationKindHelp(STREAK)).toMatch(/3 days or more/u);
  });
});
