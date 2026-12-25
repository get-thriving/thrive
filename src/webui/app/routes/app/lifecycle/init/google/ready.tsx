import { ApiError } from "@jupiter/webapi-client";
import type { LoaderFunctionArgs } from "react-router";
import { redirect } from "react-router";
import { ReasonPhrases, StatusCodes } from "http-status-codes";
import { z } from "zod";
import { parseQuery } from "zodix";
import { isAllowedOauthCallbackUrl } from "@jupiter/core/auth/oauth-callback-url.server";
import { getGuestApiClient } from "@jupiter/core/infra/api-clients.server";

import { SERVICE_PROPERTIES } from "~/logic/config.server";

const QuerySchema = z.object({
  state: z.string(),
  code: z.string().optional(),
  error: z.string().optional(),
});

// The state names where to send the code, so only one our WebAPI signed is
// followed: anyone can write a state of their own. See ADR 0028.
async function checkedRedirectState(request: Request, state: string) {
  const apiClient = await getGuestApiClient(request);
  try {
    const result = await apiClient.auth.authGoogleCheckRedirectState({ state });
    return {
      callbackSuccessUrl: result.callback_success_url,
      callbackFailureUrl: result.callback_failure_url,
    };
  } catch (error) {
    if (
      error instanceof ApiError &&
      error.status === StatusCodes.UNPROCESSABLE_ENTITY
    ) {
      throw new Response(ReasonPhrases.UNAUTHORIZED, {
        status: StatusCodes.UNAUTHORIZED,
      });
    }
    throw error;
  }
}

// @secureFn
export async function loader({ request }: LoaderFunctionArgs) {
  const query = parseQuery(request, QuerySchema);
  const decoded = await checkedRedirectState(request, query.state);

  if (
    !isAllowedOauthCallbackUrl(
      decoded.callbackSuccessUrl,
      SERVICE_PROPERTIES.webUiUrl,
    ) ||
    !isAllowedOauthCallbackUrl(
      decoded.callbackFailureUrl,
      SERVICE_PROPERTIES.webUiUrl,
    )
  ) {
    throw new Response(ReasonPhrases.UNAUTHORIZED, {
      status: StatusCodes.UNAUTHORIZED,
    });
  }

  if (query.error !== undefined || query.code === undefined) {
    return redirect(decoded.callbackFailureUrl, StatusCodes.MOVED_TEMPORARILY);
  }

  const successUrl = new URL(decoded.callbackSuccessUrl);
  successUrl.searchParams.set("state", query.state);
  successUrl.searchParams.set("code", query.code);

  return redirect(successUrl.toString(), StatusCodes.MOVED_TEMPORARILY);
}
