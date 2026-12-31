import {
  type Access,
  ADate,
  type User,
  UserAuthMethod,
  UserCategory,
  type UserFeatureFlagsControls,
  UserRole,
  type UserScoreOverview,
  type Workspace,
  type WorkspaceFeatureFlagsControls,
} from "@jupiter/webapi-client";
import { createContext } from "react";

export interface TopLevelInfo {
  today: ADate;
  userFeatureFlagControls: UserFeatureFlagsControls;
  workspaceFeatureFlagControls: WorkspaceFeatureFlagsControls;
  user: User;
  userLinkedAuthMethods: Array<UserAuthMethod>;
  userScoreOverview?: UserScoreOverview | null;
  // Where the user, or their instance, stands with its license.
  access?: Access | null;
  workspace: Workspace;
}

export const EMPTY_CONTEXT = {
  today: "2025-01-01",
  userFeatureFlagControls: {
    controls: {},
  },
  workspaceFeatureFlagControls: {
    controls: {},
  },
  user: {
    ref_id: "bad",
    version: -1,
    archived: false,
    created_time: "0",
    last_modified_time: "0",
    archived_time: "0",
    category: UserCategory.STANDARD,
    role: UserRole.STANDARD,
    email_address: "foo",
    name: "food",
    avatar_image_ref_id: null,
    timezone: "UTC",
    feature_flags: {},
    auth_sign_up_method: UserAuthMethod.LOCAL,
    verified: false,
  },
  userLinkedAuthMethods: [UserAuthMethod.LOCAL],
  userScoreOverview: undefined,
  workspace: {
    ref_id: "bad",
    version: -1,
    archived: false,
    created_time: "0",
    last_modified_time: "0",
    archived_time: "0",
    name: "food",
    feature_flags: {},
  },
};

export const TopLevelInfoContext = createContext<TopLevelInfo>(EMPTY_CONTEXT);
