import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  EntityCard,
  EntityLink,
} from "@jupiter/core/infra/component/entity-card";
import { EntityStack } from "@jupiter/core/infra/component/entity-stack";
import { makeTrunkErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { NestedOutlet } from "@jupiter/core/infra/component/layout/nested-outlet";
import { NestingAwareBlock } from "@jupiter/core/infra/component/layout/nesting-aware-block";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { handleLoaderApiError } from "@jupiter/core/infra/errors.server";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import type { StrataHandle } from "@jupiter/core/infra/strata/strata-handle";

// The admin pages are a narrow column of the places there are, and each place
// is a branch beside it (ADR 0023).
export const handle = {
  displayType: DisplayType.TRUNK,
  strata: { size: "S" } satisfies StrataHandle,
  label: "Admin",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);

  try {
    // Every place here is for admins, and the license one has nothing to load
    // yet that would refuse anyone else, so ask for something that does.
    await apiClient.admin.adminFindInvites({});
    return {};
  } catch (error) {
    handleLoaderApiError(error);
  }
}

// What it loads is only a check, which doesn't change while the admin moves
// about the places.
export const shouldRevalidate: ShouldRevalidateFunction = () => false;

export default function Admin() {
  return (
    // Not on the rail, so it says its own name.
    <EntityPanel
      kind="trunk"
      key="admin"
      title="Admin"
      selectionFollowsPage={true}
      returnLocation="/app/workspace"
    >
      <NestingAwareBlock>
        <EntityStack>
          <EntityCard entityId="admin-users">
            <EntityLink to="/app/workspace/admin/users">Users</EntityLink>
          </EntityCard>
          <EntityCard entityId="admin-license">
            <EntityLink to="/app/workspace/admin/license">License</EntityLink>
          </EntityCard>
        </EntityStack>
      </NestingAwareBlock>

      <NestedOutlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  notFound: () => `The admin pages are only for the admins of this instance!`,
  error: () => `There was an error loading the admin pages! Please try again!`,
});
