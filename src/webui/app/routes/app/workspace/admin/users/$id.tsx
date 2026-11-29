import {
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Stack,
} from "@mui/material";
import { DateTime } from "luxon";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirect,
  useActionData,
  useLoaderData,
  useNavigation,
} from "react-router";
import { useContext, useState } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";
import { timestampToDate } from "@jupiter/core/common/timestamp";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import {
  ButtonSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "@jupiter/core/infra/errors.server";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { strataEntityLabel } from "@jupiter/core/infra/strata/strata-entity-label";
import { authMethodName } from "@jupiter/core/auth/auth-method";
import { ReadOnlyField } from "@jupiter/core/infra/component/read-only-field";
import { canPromoteUser, canRemoveUser } from "@jupiter/core/users/root";
import { userRoleName } from "@jupiter/core/users/user-role";

const ParamsSchema = z.object({
  id: z.string(),
});

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("remove"),
  }),
  z.object({
    intent: z.literal("promote"),
  }),
]);

export const handle = {
  displayType: DisplayType.LEAF,
  label: strataEntityLabel("User"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const result = await apiClient.admin.adminLoadUser({ ref_id: id });
    return { user: result.user };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "remove": {
        await apiClient.admin.adminRemoveUser({ ref_id: id });
        return redirect("/app/workspace/admin/users");
      }

      case "promote": {
        await apiClient.admin.promoteToAdmin({ ref_id: id });
        return redirect(`/app/workspace/admin/users/${id}`);
      }

      default:
        throw new Response("Bad Intent", { status: 500 });
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function AdminUser() {
  const actionData = useActionData<typeof action>();
  const loaderData = useLoaderData<typeof loader>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle";
  const [confirmRemove, setConfirmRemove] = useState(false);
  const [confirmPromote, setConfirmPromote] = useState(false);

  const { user } = loaderData;
  const { summary } = user;
  const canRemove = canRemoveUser(summary, topLevelInfo.user);
  const canPromote = canPromoteUser(summary);
  const enabledFeatures = Object.entries(user.feature_flags)
    .filter(([, enabled]) => enabled)
    .map(([feature]) => feature);

  return (
    <EntityPanel
      kind="leaf"
      key={`admin/users/${summary.ref_id}`}
      fakeKey={`admin/users/${summary.ref_id}`}
      returnLocation="/app/workspace/admin/users"
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />

      <SectionCard
        title="User"
        actions={
          canRemove || canPromote ? (
            <SectionActions
              id={`admin-user-${summary.ref_id}-actions`}
              topLevelInfo={topLevelInfo}
              inputsEnabled={inputsEnabled}
              actions={[
                ...(canPromote
                  ? [
                      ButtonSingle({
                        text: "Make admin",
                        onClick: () => setConfirmPromote(true),
                      }),
                    ]
                  : []),
                ...(canRemove
                  ? [
                      ButtonSingle({
                        text: "Remove",
                        onClick: () => setConfirmRemove(true),
                      }),
                    ]
                  : []),
              ]}
            />
          ) : undefined
        }
      >
        <Stack spacing={1.25} useFlexGap>
          <ReadOnlyField id="name" label="Name" value={summary.name} />
          <ReadOnlyField
            id="email-address"
            label="Email"
            value={summary.email_address}
          />
          <ReadOnlyField
            id="role"
            label="Role"
            value={userRoleName(summary.role)}
          />
          <ReadOnlyField
            id="sign-up-method"
            label="Signed up with"
            value={authMethodName(summary.auth_sign_up_method)}
          />
          <ReadOnlyField
            id="joined"
            label="Joined"
            value={timestampToDate(summary.created_time).toLocaleString(
              DateTime.DATE_MED,
            )}
          />
          <ReadOnlyField id="timezone" label="Timezone" value={user.timezone} />
          <ReadOnlyField
            id="verified"
            label="Email verified"
            value={user.verified ? "Yes" : "No"}
          />
          <ReadOnlyField
            id="auth-methods"
            label="Can sign in with"
            value={user.linked_auth_methods.map(authMethodName).join(", ")}
          />
          <ReadOnlyField
            id="features"
            label="Features"
            value={
              enabledFeatures.length > 0 ? enabledFeatures.join(", ") : "None"
            }
          />
          <ReadOnlyField
            id="workspace"
            label="Workspace"
            value={user.workspace_name}
          />
        </Stack>

        <Dialog
          open={confirmPromote}
          onClose={() => setConfirmPromote(false)}
          disablePortal
        >
          <DialogTitle>Careful!</DialogTitle>
          <DialogContent id="admin-user-promote-message">
            Are you sure you want to make {summary.name} (
            {summary.email_address}) an admin? They will be able to see and
            remove the users of this instance. There is no going back: an admin
            can&apos;t be removed, can&apos;t become a standard user again, and
            can&apos;t close their account.
          </DialogContent>
          <DialogActions>
            <Button
              id="admin-user-promote-confirm"
              variant="contained"
              color="warning"
              type="submit"
              name="intent"
              value="promote"
              disabled={!inputsEnabled}
              onClick={() => setConfirmPromote(false)}
            >
              Make admin
            </Button>
            <Button onClick={() => setConfirmPromote(false)}>Cancel</Button>
          </DialogActions>
        </Dialog>

        <Dialog
          open={confirmRemove}
          onClose={() => setConfirmRemove(false)}
          disablePortal
        >
          <DialogTitle>Careful!</DialogTitle>
          <DialogContent id="admin-user-remove-message">
            Are you sure you want to remove {summary.name} (
            {summary.email_address})? Their account and workspace will be
            archived, and they won&apos;t be able to sign in again.
          </DialogContent>
          <DialogActions>
            <Button
              id="admin-user-remove-confirm"
              variant="contained"
              color="warning"
              type="submit"
              name="intent"
              value="remove"
              disabled={!inputsEnabled}
              onClick={() => setConfirmRemove(false)}
            >
              Remove
            </Button>
            <Button onClick={() => setConfirmRemove(false)}>Cancel</Button>
          </DialogActions>
        </Dialog>
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/admin/users",
  ParamsSchema,
  {
    notFound: () => `Could not find that user!`,
    error: () => `There was an error loading the user! Please try again!`,
  },
);
