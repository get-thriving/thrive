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

/**
 * One line for the log about an expected error: what was asked for and how it was
 * answered. Bots ask for pages that do not exist all day, and the stack of each
 * would bury everything else. It has neither the query string, which can hold
 * tokens, nor what was thrown, which can hold anything.
 */
export function describeExpectedRouteError(
  error: unknown,
  request: Request,
): string {
  const status = isRouteErrorResponse(error)
    ? `${error.status} ${error.statusText}`.trim()
    : "404 Not Found";
  return `${request.method} ${new URL(request.url).pathname}: ${status}`;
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
