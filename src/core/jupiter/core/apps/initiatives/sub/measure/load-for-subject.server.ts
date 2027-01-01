import type {
  InitiativeMeasureFindForSubjectResultEntry,
  Workspace,
} from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";

import type { InitiativeSubjectLink } from "#/core/apps/initiatives/sub/measure/subject";
import { entityLinkStd } from "#/core/common/entity-link";
import type { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

type LoggedInApiClient = Awaited<ReturnType<typeof getLoggedInApiClient>>;

/**
 * Load the initiatives something is in, with how it is going in each. Without the app
 * for them there are none.
 */
export async function loadInitiativesForSubject(
  apiClient: LoggedInApiClient,
  workspace: Workspace,
  subject: InitiativeSubjectLink,
): Promise<InitiativeMeasureFindForSubjectResultEntry[]> {
  if (!isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.INITIATIVES)) {
    return [];
  }
  const result = await apiClient.initiatives.initiativeMeasureFindForSubject({
    subject: entityLinkStd(subject.tag, subject.refId),
  });
  return result.entries;
}
