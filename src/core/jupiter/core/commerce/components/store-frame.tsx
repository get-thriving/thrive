import { DocsHelpSubject } from "@jupiter/webapi-client";
import type { ReactNode } from "react";

import { CommunityLink } from "#/core/infra/component/community-link";
import { DocsHelp } from "#/core/infra/component/docs-help";
import { LifecyclePanel } from "#/core/infra/component/layout/lifecycle-panel";
import { StandaloneContainer } from "#/core/infra/component/layout/standalone-container";
import { Logo } from "#/core/infra/component/logo";
import { SmartAppBar } from "#/core/infra/component/smart-appbar";
import { Title } from "#/core/infra/component/title";

interface StoreFrameProps {
  children: ReactNode;
}

/**
 * What the pages of the store sit in: the bare frame of the pages for people who
 * aren't signed in, since buying a self-hosted license needs no account.
 */
export function StoreFrame({ children }: StoreFrameProps) {
  return (
    <StandaloneContainer>
      <SmartAppBar>
        <Logo />

        <Title />

        <CommunityLink />

        <DocsHelp size="medium" subject={DocsHelpSubject.ROOT} />
      </SmartAppBar>

      <LifecyclePanel>{children}</LifecyclePanel>
    </StandaloneContainer>
  );
}
