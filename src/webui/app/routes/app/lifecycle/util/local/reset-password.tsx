import { DocsHelpSubject, JupiterAuthProvider } from "@jupiter/webapi-client";
import {
  FormControl,
  InputLabel,
  OutlinedInput,
  Typography,
} from "@mui/material";
import { useContext } from "react";
import type { LoaderFunctionArgs } from "react-router";
import { redirectDocument, useActionData, useNavigation } from "react-router";
import { z } from "zod";
import { parseForm } from "zodix";
import { useCanStartWorkspace } from "@jupiter/core/auth/use-can-start-workspace";
import { GlobalPropertiesContext } from "@jupiter/core/config-client";
import { CommunityLink } from "@jupiter/core/infra/component/community-link";
import { DocsHelp } from "@jupiter/core/infra/component/docs-help";
import { FieldError, GlobalError } from "@jupiter/core/infra/component/errors";
import { LifecyclePanel } from "@jupiter/core/infra/component/layout/lifecycle-panel";
import { StandaloneContainer } from "@jupiter/core/infra/component/layout/standalone-container";
import { SmartAppBar } from "@jupiter/core/infra/component/smart-appbar";
import { Logo } from "@jupiter/core/infra/component/logo";
import { Password } from "@jupiter/core/auth/component/password";
import { Title } from "@jupiter/core/infra/component/title";
import { AUTH_TOKEN_NAME } from "@jupiter/core/infra/names";
import {
  ActionsPosition,
  SectionCard,
} from "@jupiter/core/infra/component/section-card";
import {
  ActionSingle,
  NavSingle,
  NavMultipleCompact,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import { EMPTY_CONTEXT } from "@jupiter/core/infra/top-level-context";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import { getGuestApiClient } from "@jupiter/core/infra/api-clients.server";
import {
  SHOW_RECOVERY_TOKEN_PATH,
  saveRecoveryToken,
} from "@jupiter/core/auth/recovery-token.server";

import { commitSession, getSession } from "~/sessions";
import { SERVICE_PROPERTIES } from "~/logic/config.server";

const RecoverAccountFormSchema = z.object({
  emailAddress: z.string(),
  recoveryToken: z.string(),
  newPassword: z.string(),
  newPasswordRepeat: z.string(),
});

// @secureFn
export async function action({ request }: LoaderFunctionArgs) {
  const session = await getSession(request.headers.get("Cookie"));
  const apiClient = await getGuestApiClient(request);
  const form = await parseForm(request, RecoverAccountFormSchema);

  try {
    const resetPasswordResult = await apiClient.auth.resetPassword({
      email_address: form.emailAddress,
      recovery_token: form.recoveryToken,
      new_password: form.newPassword,
      new_password_repeat: form.newPasswordRepeat,
    });

    const loginResult = await apiClient.application.loginLocal({
      email_address: form.emailAddress,
      password: form.newPassword,
    });

    session.set(AUTH_TOKEN_NAME, loginResult.auth_token_ext);

    const headers = new Headers();
    headers.append("Set-Cookie", await commitSession(session));
    headers.append(
      "Set-Cookie",
      await saveRecoveryToken(
        resetPasswordResult.new_recovery_token,
        SERVICE_PROPERTIES.sessionCookieSecure,
      ),
    );
    return redirectDocument(SHOW_RECOVERY_TOKEN_PATH, { headers });
  } catch (error) {
    return handleActionApiError(error);
  }
}

export default function ResetPassword() {
  const canStartWorkspace = useCanStartWorkspace();
  const globalProperties = useContext(GlobalPropertiesContext);
  const providersEnabled =
    globalProperties.authProvider === JupiterAuthProvider.LOCAL_GOOGLE_APPLE;
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle";

  return (
    <StandaloneContainer>
      <SmartAppBar>
        <Logo />
        <Title />

        <CommunityLink />

        <DocsHelp
          size="medium"
          subject={DocsHelpSubject.ROOT}
          theId="docs-help"
        />
      </SmartAppBar>

      <LifecyclePanel>
        <GlobalError actionResult={actionData} />
        <SectionCard
          title="Reset Password"
          actionsPosition={ActionsPosition.BELOW}
          actions={
            <SectionActions
              id="reset-password"
              topLevelInfo={EMPTY_CONTEXT}
              inputsEnabled={inputsEnabled}
              actions={[
                ActionSingle({
                  text: "Reset Password",
                  value: "reset",
                  highlight: true,
                }),
                NavMultipleCompact({
                  navs: [
                    NavSingle({
                      text: "Login",
                      link: "/app/lifecycle/login/local/login",
                    }),
                    ...(canStartWorkspace
                      ? [
                          NavSingle({
                            text: "New Workspace",
                            link: "/app/lifecycle/init/local/create-user",
                          }),
                        ]
                      : []),
                  ],
                }),
              ]}
            />
          }
        >
          {providersEnabled && (
            <Typography variant="body2" color="text.secondary">
              Signed up with Google or Apple? There is no password to reset:
              sign in with them instead.
            </Typography>
          )}

          <FormControl fullWidth>
            <InputLabel htmlFor="emailAddress">Email Address</InputLabel>
            <OutlinedInput
              id="emailAddress"
              label="Email Address"
              name="emailAddress"
              type="email"
              autoComplete="email"
              readOnly={!inputsEnabled}
              disabled={!inputsEnabled}
              defaultValue={""}
            />
            <FieldError actionResult={actionData} fieldName="/email_address" />
          </FormControl>

          <FormControl fullWidth>
            <InputLabel htmlFor="recoveryToken">Recovery Token</InputLabel>
            <OutlinedInput
              id="recoveryToken"
              label="Recovery Token"
              name="recoveryToken"
              type="text"
              autoComplete="off"
              readOnly={!inputsEnabled}
              disabled={!inputsEnabled}
              defaultValue={""}
            />
            <FieldError actionResult={actionData} fieldName="/recovery_token" />
          </FormControl>

          <FormControl fullWidth>
            <InputLabel htmlFor="newPassword">New Password</InputLabel>
            <Password
              label="New Password"
              name="newPassword"
              autoComplete="new-password"
              inputsEnabled={inputsEnabled}
            />
            <FieldError actionResult={actionData} fieldName="/new_password" />
          </FormControl>

          <FormControl fullWidth>
            <InputLabel htmlFor="newPasswordRepeat">
              Repeat New Password
            </InputLabel>
            <Password
              label="Repeat New Password"
              name="newPasswordRepeat"
              inputsEnabled={inputsEnabled}
            />
            <FieldError
              actionResult={actionData}
              fieldName="/new_password_repeat"
            />
          </FormControl>
        </SectionCard>
      </LifecyclePanel>
    </StandaloneContainer>
  );
}
