// @ts-check
// What leaves the process in a Sentry event (ADR 0025).
//
// Thrive holds journals, plans and contacts, so an event never carries a request
// body, a cookie, a query string or a credential header, and the breadcrumbs
// leave out what the console printed. This is plain JavaScript, not TypeScript,
// because the Node `--import` file runs before anything is built and shares it
// with the browser code.

/** Headers that carry a credential or the page the user was on. */
const SENSITIVE_HEADERS = new Set([
  "authorization",
  "proxy-authorization",
  "cookie",
  "set-cookie",
  "x-api-key",
  "referer",
]);

/**
 * A URL without its query string or fragment, which can carry tokens, OAuth
 * codes and the text of a search.
 *
 * @param {string} url
 * @returns {string}
 */
export function stripQuery(url) {
  return url.split(/[?#]/, 1)[0];
}

/**
 * @param {import("@sentry/react-router").ErrorEvent} event
 * @returns {import("@sentry/react-router").ErrorEvent}
 */
export function scrubEvent(event) {
  const request = event.request;
  if (request !== undefined) {
    delete request.data;
    delete request.cookies;
    delete request.query_string;
    if (typeof request.url === "string") {
      request.url = stripQuery(request.url);
    }
    if (request.headers !== undefined) {
      request.headers = Object.fromEntries(
        Object.entries(request.headers).filter(
          ([name]) => !SENSITIVE_HEADERS.has(name.toLowerCase()),
        ),
      );
    }
  }
  delete event.user;
  return event;
}

/**
 * @param {import("@sentry/react-router").Breadcrumb} breadcrumb
 * @returns {import("@sentry/react-router").Breadcrumb | null}
 */
export function scrubBreadcrumb(breadcrumb) {
  if (breadcrumb.category === "console") {
    // Whatever the app printed, which can be anything the user typed.
    return null;
  }
  const data = breadcrumb.data;
  if (data !== undefined) {
    for (const key of ["url", "from", "to"]) {
      if (typeof data[key] === "string") {
        data[key] = stripQuery(data[key]);
      }
    }
  }
  return breadcrumb;
}
