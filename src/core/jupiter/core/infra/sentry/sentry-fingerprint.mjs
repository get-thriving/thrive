// @ts-check
// How the WebUI's events are grouped into issues (ADR 0025).
//
// The generated API client throws one `ApiError` for every failed call, from one
// place in its own code. Left to the stack, a 502 from the web API, a 500 from a
// loader and an expired token all become one issue that says "ApiError", and
// each endpoint's failures cannot be counted or silenced apart. Each endpoint is
// a use case, so grouping by endpoint and status groups by use case. This is
// plain JavaScript, not TypeScript, for the reason `sentry-scrub.mjs` is.

/**
 * @typedef {Error & { status: number, request: { method: string, url: string } }} ApiError
 */

/**
 * @param {unknown} error
 * @returns {error is ApiError}
 */
function isApiError(error) {
  if (!(error instanceof Error) || error.name !== "ApiError") {
    return false;
  }
  const { status, request } = /** @type {Partial<ApiError>} */ (error);
  return (
    typeof status === "number" &&
    typeof request?.method === "string" &&
    typeof request?.url === "string"
  );
}

/**
 * Groups the failures of an API call by endpoint and status, and says which in
 * tags. Anything else keeps Sentry's own grouping.
 *
 * @param {import("@sentry/react-router").ErrorEvent} event
 * @param {import("@sentry/react-router").EventHint} [hint]
 * @returns {import("@sentry/react-router").ErrorEvent}
 */
export function fingerprintEvent(event, hint) {
  const error = hint?.originalException;
  if (!isApiError(error)) {
    return event;
  }
  const { method, url } = error.request;
  event.fingerprint = ["api-error", method, url, String(error.status)];
  event.tags = {
    ...event.tags,
    api_endpoint: url,
    api_status: String(error.status),
  };
  return event;
}
