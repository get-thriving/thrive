import type { LoaderFunctionArgs } from "react-router";
import { redirect } from "react-router";
import { makeRootErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { handleLoaderApiError } from "@jupiter/core/infra/errors.server";
import { getGuestApiClient } from "@jupiter/core/infra/api-clients.server";

import { requireStore } from "~/routes/app/public/store/store.server";

// @secureFn
export async function loader({ request }: LoaderFunctionArgs) {
  requireStore();
  const apiClient = await getGuestApiClient(request);

  try {
    const result = await apiClient.commerce.loadSelfHostedPortal({});
    // Stripe's own login page, which asks for the email that paid and sends a
    // link to it. Where its address isn't set up the WebAPI says so as an error.
    return redirect(result.login_url);
  } catch (error) {
    handleLoaderApiError(error);
  }
}

// The loader always sends the buyer on, or fails.
export default function SelfHostedStoreManage() {
  return null;
}

export const ErrorBoundary = makeRootErrorBoundary({
  error: () =>
    `There was an error finding your subscription! Please try again!`,
});
