import {
  ApiError,
  DocsHelpSubject,
  InviteStatus,
} from "@jupiter/webapi-client";
import { Alert, FormControl, InputLabel, OutlinedInput } from "@mui/material";
import type { ActionFunctionArgs, LoaderFunctionArgs } from "react-router";
import {
  redirect,
  useActionData,
  useLoaderData,
  useNavigation,
} from "react-router";
import { StatusCodes } from "http-status-codes";
import { z } from "zod";
import { parseForm } from "zodix";
import { CommunityLink } from "@jupiter/core/infra/component/community-link";
import { DocsHelp } from "@jupiter/core/infra/component/docs-help";
import { makeRootErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "@jupiter/core/infra/component/errors";
import { LifecyclePanel } from "@jupiter/core/infra/component/layout/lifecycle-panel";
import { StandaloneContainer } from "@jupiter/core/infra/component/layout/standalone-container";
import { SmartAppBar } from "@jupiter/core/infra/component/smart-appbar";
import { Logo } from "@jupiter/core/infra/component/logo";
import { Password } from "@jupiter/core/auth/component/password";
import { Title } from "@jupiter/core/infra/component/title";
import { hasInvites } from "@jupiter/core/hosting";
import {
  ActionSingle,
  NavSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import {
  ActionsPosition,
  SectionCard,
} from "@jupiter/core/infra/component/section-card";
import { EMPTY_CONTEXT } from "@jupiter/core/infra/top-level-context";
import { AUTH_TOKEN_NAME } from "@jupiter/core/infra/names";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import { getGuestApiClient } from "@jupiter/core/infra/api-clients.server";

import {
  emailVerificationVerifyUrl,
  redirectForLifecycleState,
  signUpUrl,
} from "~/routes/app/lifecycle/lifecycle-redirects.server";
import { commitSession, getSession } from "~/sessions";

const InitCreateUserInviteFormSchema = z.object({
  inviteId: z.string(),
  userEmailAddress: z.string(),
  userName: z.string(),
  authPassword: z.string(),
  authPasswordRepeat: z.string(),
});

function problemWithStatus(status: InviteStatus): string | null {
  switch (status) {
    case InviteStatus.PENDING:
      return null;
    case InviteStatus.USED:
      return "This invite was already used.";
    case InviteStatus.EXPIRED:
      return "This invite has expired. Ask an admin of the instance for a new one.";
    case InviteStatus.REVOKED:
      return "This invite was revoked. Ask an admin of the instance for a new one.";
  }
}

// @secureFn
export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getGuestApiClient(request);
  const result = await apiClient.application.loadTopLevelInfo({});
  if (result.user) {
    return redirectForLifecycleState(result);
  }
  // Hosted lets anyone sign up, so it has no invites.
  if (!hasInvites(result.hosting)) {
    return redirect(signUpUrl(result));
  }

  const inviteId = new URL(request.url).searchParams.get("invite");
  if (inviteId === null || inviteId.trim() === "") {
    return {
      inviteId: "",
      invite: null,
      problem:
        "This page needs an invite. Ask an admin of the instance for one.",
    };
  }

  try {
    const invite = await apiClient.application.initLoadUserInvite({
      invite_external_id: inviteId,
    });
    return {
      inviteId,
      invite: {
        emailAddress: invite.email_address,
        invitedByName: invite.invited_by_name,
        invitedByEmailAddress: invite.invited_by_email_address,
        note: invite.note ?? null,
      },
      problem: problemWithStatus(invite.status),
    };
  } catch (error) {
    // An id that is no invite, or isn't an id at all.
    if (
      error instanceof ApiError &&
      (error.status === StatusCodes.NOT_FOUND ||
        error.status === StatusCodes.UNPROCESSABLE_ENTITY)
    ) {
      return {
        inviteId,
        invite: null,
        problem: "This invite does not exist. Check the link you were sent.",
      };
    }
    throw error;
  }
}

// @secureFn
export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getGuestApiClient(request);
  const session = await getSession(request.headers.get("Cookie"));
  const form = await parseForm(request, InitCreateUserInviteFormSchema);

  try {
    const result = await apiClient.application.initCreateUserInvite({
      invite_external_id: form.inviteId,
      user_email_address: form.userEmailAddress,
      user_name: form.userName,
      auth_password: form.authPassword,
      auth_password_repeat: form.authPasswordRepeat,
    });

    session.set(AUTH_TOKEN_NAME, result.auth_token_ext);

    return redirect(emailVerificationVerifyUrl(), {
      headers: {
        "Set-Cookie": await commitSession(session),
      },
    });
  } catch (error) {
    if (error instanceof ApiError && error.status === StatusCodes.CONFLICT) {
      return redirect("/app/lifecycle/util/user-already-exists");
    }

    return handleActionApiError(error);
  }
}

export default function InitCreateUserInvite() {
  const actionData = useActionData<typeof action>();
  const loaderData = useLoaderData<typeof loader>();
  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle";

  const { invite, problem } = loaderData;
  const canCreate = invite !== null && problem === null;

  return (
    <StandaloneContainer>
      <SmartAppBar>
        <Logo />

        <Title />

        <CommunityLink />

        <DocsHelp size="medium" subject={DocsHelpSubject.ROOT} />
      </SmartAppBar>

      <LifecyclePanel narrow>
        {/* A submit that failed because of the invite is explained by the
            problem the reloaded page shows, so the error is not shown twice. */}
        {problem === null && <GlobalError actionResult={actionData} />}
        <SectionCard
          title="New Account"
          actionsPosition={ActionsPosition.BELOW}
          actions={
            <SectionActions
              id="init-create-user-invite"
              topLevelInfo={EMPTY_CONTEXT}
              inputsEnabled={inputsEnabled}
              actions={[
                ...(canCreate
                  ? [
                      ActionSingle({
                        text: "Create",
                        value: "create",
                        highlight: true,
                      }),
                    ]
                  : []),
                NavSingle({
                  text: "Login",
                  link: "/app/lifecycle/login/local/login",
                }),
              ]}
            />
          }
        >
          {problem !== null && (
            <Alert severity="error" id="invite-problem">
              {problem}
            </Alert>
          )}

          {canCreate && (
            <>
              <Alert severity="info" id="invite-invited-by">
                You were invited by {invite.invitedByName} (
                {invite.invitedByEmailAddress}).
              </Alert>

              {invite.note !== null && (
                <Alert severity="info" id="invite-note" icon={false}>
                  {invite.note}
                </Alert>
              )}

              <input
                type="hidden"
                name="inviteId"
                value={loaderData.inviteId}
              />
              {/* The invite is for this address, and the sign-up has to use it. */}
              <input
                type="hidden"
                name="userEmailAddress"
                value={invite.emailAddress}
              />

              <FormControl fullWidth>
                <InputLabel
                  htmlFor="userEmailAddressShown"
                  id="userEmailAddressShown"
                  shrink
                >
                  Your Email Address
                </InputLabel>
                <OutlinedInput
                  id="userEmailAddressShown"
                  type="email"
                  label="Your Email Address"
                  notched
                  readOnly
                  value={invite.emailAddress}
                />
                <FieldError
                  actionResult={actionData}
                  fieldName="/user_email_address"
                />
              </FormControl>

              <FormControl fullWidth>
                <InputLabel htmlFor="userName-input" id="userName">
                  Your Name
                </InputLabel>
                <OutlinedInput
                  id="userName-input"
                  label="Your Name"
                  name="userName"
                  readOnly={!inputsEnabled}
                  disabled={!inputsEnabled}
                  defaultValue={""}
                />
                <FieldError actionResult={actionData} fieldName="/user_name" />
              </FormControl>

              <FormControl fullWidth>
                <InputLabel htmlFor="authPassword" id="authPassword">
                  Password
                </InputLabel>
                <Password
                  label="Password"
                  name="authPassword"
                  autoComplete="new-password"
                  inputsEnabled={inputsEnabled}
                />
                <FieldError
                  actionResult={actionData}
                  fieldName="/auth_password"
                />
              </FormControl>

              <FormControl fullWidth>
                <InputLabel
                  htmlFor="authPasswordRepeat"
                  id="authPasswordRepeat"
                >
                  Password Repeat
                </InputLabel>
                <Password
                  label="Password Repeat"
                  name="authPasswordRepeat"
                  inputsEnabled={inputsEnabled}
                />
                <FieldError
                  actionResult={actionData}
                  fieldName="/auth_password_repeat"
                />
              </FormControl>
            </>
          )}
        </SectionCard>
      </LifecyclePanel>
    </StandaloneContainer>
  );
}

export const ErrorBoundary = makeRootErrorBoundary({
  error: () => `There was an error creating your account! Please try again!`,
});
