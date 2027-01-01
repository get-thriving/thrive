import type {
  EntityId,
  InitiativeFindArgs,
  InitiativeFindResultEntry,
  Workspace,
} from "@jupiter/webapi-client";
import { InitiativeStatus, WorkspaceFeature } from "@jupiter/webapi-client";

import type { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

type LoggedInApiClient = Awaited<ReturnType<typeof getLoggedInApiClient>>;

/** What the widgets of the home page show of the initiatives. */
export interface InitiativesForHome {
  inProgress: InitiativeFindResultEntry[];
  /** The ones picked for the widgets that show one. */
  chosen: InitiativeFindResultEntry[];
}

/**
 * Load the initiatives the widgets of the home page need, and how each is going.
 *
 * The chosen ones are found rather than loaded, which leaves out those that were
 * archived or are no longer shared, where a load would fail the whole page.
 */
export async function loadInitiativesForHome(
  apiClient: LoggedInApiClient,
  workspace: Workspace,
  needs: { inProgress: boolean; chosenRefIds: EntityId[] },
): Promise<InitiativesForHome> {
  async function find(
    which: Pick<InitiativeFindArgs, "filter_ref_ids" | "filter_statuses">,
  ): Promise<InitiativeFindResultEntry[]> {
    const result = await apiClient.initiatives.initiativeFind({
      allow_archived: false,
      include_measures: true,
      include_tags: false,
      include_life_plan: false,
      include_notes: false,
      ...which,
    });
    return result.entries;
  }

  const isAvailable = isWorkspaceFeatureAvailable(
    workspace,
    WorkspaceFeature.INITIATIVES,
  );
  const [inProgress, chosen] = await Promise.all([
    isAvailable && needs.inProgress
      ? find({ filter_statuses: [InitiativeStatus.IN_PROGRESS] })
      : [],
    isAvailable && needs.chosenRefIds.length > 0
      ? find({ filter_ref_ids: needs.chosenRefIds })
      : [],
  ]);
  return { inProgress, chosen };
}
