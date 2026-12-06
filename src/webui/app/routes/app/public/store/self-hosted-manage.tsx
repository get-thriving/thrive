import { Alert } from "@mui/material";
import type { LoaderFunctionArgs } from "react-router";
import { redirect } from "react-router";
import { StoreFrame } from "@jupiter/core/commerce/components/store-frame";
import { makeRootErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import {
  ActionsPosition,
  SectionCard,
} from "@jupiter/core/infra/component/section-card";
import {
  NavSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import { EMPTY_CONTEXT } from "@jupiter/core/infra/top-level-context";
import { handleLoaderApiError } from "@jupiter/core/infra/errors.server";
import { getGuestApiClient } from "@jupiter/core/infra/api-clients.server";
import { SELF_HOSTED_STORE_PATH } from "@jupiter/core/infra/routes";

import { requireStore } from "~/routes/app/public/store/store.server";

// @secureFn
export async function loader({ request }: LoaderFunctionArgs) {
  requireStore();
  const apiClient = await getGuestApiClient(request);

  try {
    const result = await apiClient.commerce.loadSelfHostedPortal({});
    // Stripe's own login page, which asks for the email that paid and sends a
    // link to it. Where it isn't set up there is nowhere to go, and the page
    // says how else to get in.
    if (result.login_url) {
      return redirect(result.login_url);
    }
    return null;
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export default function SelfHostedStoreManage() {
  return (
    <StoreFrame>
      <SectionCard
        title="Manage your subscription"
        actionsPosition={ActionsPosition.BELOW}
        actions={
          <SectionActions
            id="self-hosted-store-manage"
            topLevelInfo={EMPTY_CONTEXT}
            inputsEnabled={true}
            actions={[
              NavSingle({
                text: "Email me my license",
                link: `${SELF_HOSTED_STORE_PATH}/license`,
              }),
            ]}
          />
        }
      >
        <Alert severity="info" variant="outlined">
          There is no page to manage subscriptions here right now. Every license
          email has a link to it: open the latest one. If you can&apos;t find
          it, ask for your license again, and the new email has the link.
        </Alert>
      </SectionCard>
    </StoreFrame>
  );
}

export const ErrorBoundary = makeRootErrorBoundary({
  error: () =>
    `There was an error finding your subscription! Please try again!`,
});
