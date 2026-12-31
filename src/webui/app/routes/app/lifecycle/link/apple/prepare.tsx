import type { LoaderFunctionArgs } from "react-router";
import { redirect } from "react-router";
import { saveAppleOauthState } from "@jupiter/core/auth/sub/apple/oauth-state.server";
import { GLOBAL_PROPERTIES } from "@jupiter/core/config-server";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";

import { SERVICE_PROPERTIES } from "~/logic/config.server";

const APPLE_INIT_CALLBACK_PATH = "/app/lifecycle/link/apple/link-auth";
const APPLE_READY_PATH = "/app/lifecycle/init/apple/ready";
const APPLE_LOGIN_FAILURE_PATH = "/app/workspace/account";

// Linking starts from the account page and goes back there, never to an app's
// consent page, so it carries no returnTo the way signing in does.
function appleOAuthRedirectUrls() {
  const callbackSuccessUrl = new URL(
    APPLE_INIT_CALLBACK_PATH,
    SERVICE_PROPERTIES.webUiUrl,
  );
  const callbackFailureUrl = new URL(
    APPLE_LOGIN_FAILURE_PATH,
    SERVICE_PROPERTIES.webUiUrl,
  );
  // Apple only accepts an HTTPS redirect URI on a registered domain, so the
  // ready URL is the hosted global one even when this WebUI is local.
  const readyUrl = new URL(
    APPLE_READY_PATH,
    GLOBAL_PROPERTIES.hostedGlobalWebUiUrl,
  ).toString();

  return {
    readyUrl,
    callbackSuccessUrl: callbackSuccessUrl.toString(),
    callbackFailureUrl: callbackFailureUrl.toString(),
  };
}

// @secureFn
export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { readyUrl, callbackSuccessUrl, callbackFailureUrl } =
    appleOAuthRedirectUrls();

  const result = await apiClient.auth.authAppleGetAuthorisationUrl({
    ready_url: readyUrl,
    callback_success_url: callbackSuccessUrl,
    callback_failure_url: callbackFailureUrl,
  });

  return redirect(result.authorisation_url, {
    headers: {
      "Set-Cookie": await saveAppleOauthState(
        result.state,
        SERVICE_PROPERTIES.sessionCookieSecure,
      ),
    },
  });
}
