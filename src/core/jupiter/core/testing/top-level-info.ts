// The top level info a component sees in a test: a standard user with every
// feature open, in a workspace with every feature open. See ADR 0027.
import {
  type TopLevelInfo,
  EMPTY_CONTEXT,
} from "#/core/infra/top-level-context";
import { aUser } from "#/core/users/testing/user";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

export function makeTopLevelInfo(
  overrides: Partial<TopLevelInfo> = {},
): TopLevelInfo {
  return {
    ...EMPTY_CONTEXT,
    today: "2026-06-15",
    user: aUser(),
    workspace: aWorkspace(),
    ...overrides,
  };
}
