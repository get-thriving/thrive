import {
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControl,
  InputLabel,
  OutlinedInput,
  Stack,
  Typography,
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
import {
  canRevokeInvite,
  inviteStatusName,
} from "@jupiter/core/admin/invite-status";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { ReadOnlyField } from "@jupiter/core/infra/component/read-only-field";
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

import { SERVICE_PROPERTIES } from "~/logic/config.server";

const ParamsSchema = z.object({
  id: z.string(),
});

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("revoke"),
  }),
]);

export const handle = {
  displayType: DisplayType.LEAF,
  label: strataEntityLabel("Invite"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const result = await apiClient.admin.adminLoadInvite({ ref_id: id });
    // The WebAPI does not know where the web UI is, which does.
    const webUiUrl = SERVICE_PROPERTIES.webUiUrl.replace(/\/+$/, "");
    const inviteLink = `${webUiUrl}${result.invite_path}?invite=${encodeURIComponent(
      result.invite.external_id,
    )}`;
    return { invite: result.invite, inviteLink };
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
      case "revoke": {
        await apiClient.admin.adminRevokeInvite({ ref_id: id });
        return redirect(`/app/workspace/admin/users/invites/${id}`);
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

export default function AdminInvite() {
  const actionData = useActionData<typeof action>();
  const { invite, inviteLink } = useLoaderData<typeof loader>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle";
  const [confirmRevoke, setConfirmRevoke] = useState(false);
  const [hasCopied, setHasCopied] = useState(false);

  const canRevoke = canRevokeInvite(invite.status);
  const dateOf = (timestamp: string) =>
    timestampToDate(timestamp).toLocaleString(DateTime.DATE_MED);

  async function copyToClipboard() {
    await navigator.clipboard.writeText(inviteLink);
    setHasCopied(true);
  }

  return (
    <EntityPanel
      kind="leaf"
      key={`admin/users/invites/${invite.ref_id}`}
      fakeKey={`admin/users/invites/${invite.ref_id}`}
      returnLocation="/app/workspace/admin/users"
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />

      <SectionCard
        title="Invite"
        actions={
          <SectionActions
            id={`admin-invite-${invite.ref_id}-actions`}
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ...(canRevoke
                ? [
                    ButtonSingle({
                      text: hasCopied ? "Copied" : "Copy link",
                      onClick: copyToClipboard,
                      highlight: true,
                    }),
                    ButtonSingle({
                      text: "Revoke",
                      onClick: () => setConfirmRevoke(true),
                    }),
                  ]
                : []),
            ]}
          />
        }
      >
        <Stack spacing={1.25} useFlexGap>
          <ReadOnlyField
            id="email-address"
            label="Email"
            value={invite.email_address}
          />
          <ReadOnlyField
            id="status"
            label="Status"
            value={inviteStatusName(invite.status)}
          />
          <ReadOnlyField
            id="created"
            label="Created"
            value={dateOf(invite.created_time)}
          />
          <ReadOnlyField
            id="expires"
            label="Expires"
            value={dateOf(invite.expires_time)}
          />
          {invite.note && (
            <ReadOnlyField id="note" label="Note" value={invite.note} />
          )}
        </Stack>

        {canRevoke && (
          <>
            <Typography variant="body1" sx={{ marginTop: "1rem" }}>
              Send this link to {invite.email_address}. It only works for that
              address, and only until it expires or is used.
            </Typography>

            <FormControl fullWidth sx={{ marginTop: "0.5rem" }}>
              <InputLabel htmlFor="invite-link" id="invite-link-label" shrink>
                Invite link
              </InputLabel>
              <OutlinedInput
                id="invite-link"
                label="Invite link"
                notched
                readOnly
                value={inviteLink}
                onFocus={(event) => event.target.select()}
              />
            </FormControl>
          </>
        )}

        <Dialog
          open={confirmRevoke}
          onClose={() => setConfirmRevoke(false)}
          disablePortal
        >
          <DialogTitle>Careful!</DialogTitle>
          <DialogContent id="admin-invite-revoke-message">
            Are you sure you want to revoke the invite for{" "}
            {invite.email_address}? The link will stop working.
          </DialogContent>
          <DialogActions>
            <Button
              id="admin-invite-revoke-confirm"
              variant="contained"
              color="warning"
              type="submit"
              name="intent"
              value="revoke"
              disabled={!inputsEnabled}
              onClick={() => setConfirmRevoke(false)}
            >
              Revoke
            </Button>
            <Button onClick={() => setConfirmRevoke(false)}>Cancel</Button>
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
    notFound: () => `Could not find that invite!`,
    error: () => `There was an error loading the invite! Please try again!`,
  },
);
