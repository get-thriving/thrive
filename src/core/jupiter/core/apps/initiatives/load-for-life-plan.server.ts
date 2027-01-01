import type {
  InitiativeFindArgs,
  InitiativeFindResultEntry,
  Workspace,
} from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";

import type { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

type LoggedInApiClient = Awaited<ReturnType<typeof getLoggedInApiClient>>;

/**
 * Load the initiatives of a part of the life plan, and how each is going, or of all
 * of it. Without the app for them there are none.
 */
export async function loadInitiativesForLifePlan(
  apiClient: LoggedInApiClient,
  workspace: Workspace,
  part: Pick<
    InitiativeFindArgs,
    "filter_aspect_ref_ids" | "filter_chapter_ref_ids" | "filter_goal_ref_ids"
  > = {},
): Promise<InitiativeFindResultEntry[]> {
  if (!isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.INITIATIVES)) {
    return [];
  }
  const result = await apiClient.initiatives.initiativeFind({
    allow_archived: false,
    include_measures: true,
    include_tags: false,
    include_life_plan: false,
    include_notes: false,
    ...part,
  });
  return result.entries;
}
