import { Typography, styled } from "@mui/material";
import type { LoaderFunctionArgs } from "react-router";
import { redirect, useLoaderData } from "react-router";
import { useState } from "react";
import { CommunityLink } from "@jupiter/core/infra/component/community-link";
import { DocsHelp } from "@jupiter/core/infra/component/docs-help";
import { makeRootErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { LifecyclePanel } from "@jupiter/core/infra/component/layout/lifecycle-panel";
import { StandaloneContainer } from "@jupiter/core/infra/component/layout/standalone-container";
import { SmartAppBar } from "@jupiter/core/infra/component/smart-appbar";
import { Logo } from "@jupiter/core/infra/component/logo";
import { Title } from "@jupiter/core/infra/component/title";
import {
  ActionsPosition,
  SectionCard,
} from "@jupiter/core/infra/component/section-card";
import { EMPTY_CONTEXT } from "@jupiter/core/infra/top-level-context";
import { DocsHelpSubject } from "@jupiter/webapi-client";
import {
  ButtonSingle,
  NavSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { loadRecoveryToken } from "@jupiter/core/auth/recovery-token.server";

import { redirectForLifecycleState } from "~/routes/app/lifecycle/lifecycle-redirects.server";

// @secureFn
export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const response = await apiClient.application.loadTopLevelInfo({});

  if (!response.user || !response.user.verified || !response.workspace) {
    return redirectForLifecycleState(response);
  }

  const recoveryToken = await loadRecoveryToken(request.headers.get("Cookie"));
  if (recoveryToken === null) {
    // Shown already and gone, or never made: there is nothing to show.
    return redirect("/app/workspace");
  }

  return { recoveryToken };
}

// @secureFn
export default function ShowRecoveryToken() {
  const { recoveryToken } = useLoaderData<typeof loader>();

  const [hasCopied, setHasCopied] = useState(false);

  async function copyToClipboard() {
    await navigator.clipboard.writeText(recoveryToken);
    setHasCopied(true);
  }

  return (
    <StandaloneContainer>
      <SmartAppBar>
        <Logo />
        <Title />

        <CommunityLink />

        <DocsHelp size="medium" subject={DocsHelpSubject.ROOT} />
      </SmartAppBar>

      <LifecyclePanel>
        <SectionCard
          title="Your Recovery Token"
          actionsPosition={ActionsPosition.BELOW}
          actions={
            <SectionActions
              id="recovery-token"
              topLevelInfo={EMPTY_CONTEXT}
              inputsEnabled={true}
              actions={[
                ButtonSingle({
                  text: hasCopied ? "Copied" : "Copy",
                  onClick: copyToClipboard,
                  disabled: hasCopied,
                  highlight: true,
                }),
                NavSingle({
                  text: "To Workspace",
                  link: "/app/workspace",
                }),
              ]}
            />
          }
        >
          <Typography variant="body1">
            This is your recovery token! It is used to recover your account in
            the case you forget your password!{" "}
            <em>Store it in a safe place!</em>
          </Typography>
          <RecoveryTokenBox variant="body2">{recoveryToken}</RecoveryTokenBox>
        </SectionCard>
      </LifecyclePanel>
    </StandaloneContainer>
  );
}

export const ErrorBoundary = makeRootErrorBoundary({
  error: () =>
    `There was an error showing your recovery token! Please try again!`,
});

const RecoveryTokenBox = styled(Typography)(({ theme }) => ({
  marginTop: "1rem",
  padding: "0.5rem",
  textAlign: "center",
  fontSize: "1.2rem",
  borderRadius: "0.25rem",
  backgroundColor: theme.palette.success.dark,
  color: theme.palette.success.contrastText,
}));
