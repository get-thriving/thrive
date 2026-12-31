import { DocsHelpSubject } from "@jupiter/webapi-client";
import { Alert, FormControl, InputLabel, OutlinedInput } from "@mui/material";
import type { ActionFunctionArgs, LoaderFunctionArgs } from "react-router";
import {
  redirectDocument,
  useActionData,
  useLoaderData,
  useNavigation,
  useSearchParams,
} from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm, parseQuery } from "zodix";
import { CommunityLink } from "@jupiter/core/infra/component/community-link";
import { DocsHelp } from "@jupiter/core/infra/component/docs-help";
import { makeRootErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "@jupiter/core/infra/component/errors";
import { LifecyclePanel } from "@jupiter/core/infra/component/layout/lifecycle-panel";
import { StandaloneContainer } from "@jupiter/core/infra/component/layout/standalone-container";
import { SmartAppBar } from "@jupiter/core/infra/component/smart-appbar";
import { Logo } from "@jupiter/core/infra/component/logo";
import { Password } from "@jupiter/core/auth/component/password";
import { LifecycleOAuthProviderButtons } from "@jupiter/core/auth/component/lifecycle-oauth-provider-buttons";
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
import { oauthReturnToFromUrl } from "@jupiter/core/auth/oauth-return-to";
import { hasShellFeature, ShellFeature } from "@jupiter/core/frontdoor";

import { ServicePropertiesContext } from "~/logic/config";
import { useOAuthProviderButtonProps } from "~/logic/native-sign-in";
import { signUpNav } from "~/routes/app/lifecycle/lifecycle-redirects.server";
import { commitSession, getSession } from "~/sessions";

const LoginFormSchema = z.object({
  emailAddress: z.string(),
  password: z.string(),
});

const QuerySchema = z.object({
  authError: z.string().optional(),
  returnTo: z.string().optional(),
});

// @secureFn
export async function loader({ request }: LoaderFunctionArgs) {
  const session = await getSession(request.headers.get("Cookie"));
  const apiClient = await getGuestApiClient(request);

  const returnTo = oauthReturnToFromUrl(request.url);

  const result = await apiClient.application.loadTopLevelInfo({});
  if (session.has(AUTH_TOKEN_NAME) && (result.user || result.workspace)) {
    return redirectDocument(returnTo ?? "/app/workspace");
  }

  return { signUpNav: signUpNav(result) };
}

// @secureFn
export async function action({ request }: ActionFunctionArgs) {
  const session = await getSession(request.headers.get("Cookie"));
  const apiClient = await getGuestApiClient(request);
  const form = await parseForm(request, LoginFormSchema);

  try {
    const result = await apiClient.application.loginLocal({
      email_address: form.emailAddress,
      password: form.password,
    });

    session.set(AUTH_TOKEN_NAME, result.auth_token_ext);

    // Login succeeded, send them back to what they came for, or the home page.
    return redirectDocument(
      oauthReturnToFromUrl(request.url) ?? "/app/workspace",
      {
        headers: {
          "Set-Cookie": await commitSession(session),
        },
      },
    );
  } catch (error) {
    return handleActionApiError(error);
  }
}

// @secureFn
export default function Login() {
  const actionData = useActionData<typeof action>();
  const loaderData = useLoaderData<typeof loader>();
  const navigation = useNavigation();
  const [queryRaw] = useSearchParams();
  const query = parseQuery(queryRaw, QuerySchema);

  const serviceProperties = useContext(ServicePropertiesContext);
  const oauthProviderButtonProps = useOAuthProviderButtonProps();
  const canPickServer = hasShellFeature(
    serviceProperties.frontDoorInfo,
    ShellFeature.LOCAL_PICKER,
  );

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

      <LifecyclePanel narrow>
        <GlobalError actionResult={actionData} />
        {query.authError && <Alert severity="warning">{query.authError}</Alert>}
        <SectionCard
          title="Login"
          actionsPosition={ActionsPosition.BELOW}
          actions={
            <SectionActions
              id="login"
              topLevelInfo={EMPTY_CONTEXT}
              inputsEnabled={inputsEnabled}
              actions={[
                ActionSingle({
                  text: "Login",
                  value: "login",
                  highlight: true,
                }),
                NavMultipleCompact({
                  navs: [
                    ...(loaderData.signUpNav !== null
                      ? [
                          NavSingle({
                            text: loaderData.signUpNav.text,
                            link: loaderData.signUpNav.link,
                          }),
                        ]
                      : []),
                    NavSingle({
                      text: "Reset Password",
                      link: "/app/lifecycle/util/local/reset-password",
                    }),
                    NavSingle({
                      text: "Pick Server",
                      link: "/app/pick-server",
                      disabled: !canPickServer,
                    }),
                  ],
                }),
              ]}
            />
          }
        >
          <LifecycleOAuthProviderButtons
            {...oauthProviderButtonProps}
            returnTo={query.returnTo}
          />

          <FormControl fullWidth>
            <InputLabel htmlFor="emailAddress-input" id="emailAddress">
              Email Address
            </InputLabel>
            <OutlinedInput
              id="emailAddress-input"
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
            <InputLabel htmlFor="password" id="password">
              Password
            </InputLabel>
            <Password
              label="Password"
              name="password"
              autoComplete="current-password"
              inputsEnabled={inputsEnabled}
            />
            <FieldError actionResult={actionData} fieldName="/password" />
          </FormControl>
        </SectionCard>
      </LifecyclePanel>
    </StandaloneContainer>
  );
}

export const ErrorBoundary = makeRootErrorBoundary({
  error: () => `There was an error logging in! Please try again!`,
});
