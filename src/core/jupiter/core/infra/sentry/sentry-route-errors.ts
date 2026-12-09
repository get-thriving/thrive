import * as Sentry from "@sentry/react-router";
import { isRouteErrorResponse } from "react-router";

/**
 * Whether a router error is the app working as intended, so not an issue: a
 * thrown response below 500 (not found, forbidden, a session to renew) or a URL
 * no route matches, which bots and typos produce all day. A thrown 5xx is not.
 */
export function isExpectedRouteError(error: unknown): boolean {
  if (isRouteErrorResponse(error)) {
    return error.status < 500;
  }

  return error instanceof Error && error.message.startsWith("No route matches");
}

/** `HydratedRouter`'s `onError`: Sentry's, without the expected errors. */
export function onClientRouteError(
  error: unknown,
  info: Parameters<typeof Sentry.sentryOnError>[1],
): void {
  if (isExpectedRouteError(error)) {
    return;
  }

  Sentry.sentryOnError(error, info);
}
